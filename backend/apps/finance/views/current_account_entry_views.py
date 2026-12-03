from typing import cast, final

from django.http import HttpResponse
from django.utils import timezone
from django.utils.text import slugify
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.accounts.models import User
from apps.core.infrastructure.api.deferred_join_pagination import DeferredJoinPaginationMixin
from apps.core.infrastructure.api.filters import QuerySearchFilter
from apps.condominiums.models import Condominium, Unit
from apps.core.infrastructure.scoping import CompanyScopedViewSetMixin, scope_to_company

from ..filters import CurrentAccountEntryFilter
from ..models import CurrentAccountEntry
from ..serializers import (
    AccountabilityPageQuerySerializer,
    AccountabilityQuerySerializer,
    AdministrationFeeQuerySerializer,
    AdministrationFeeReportSerializer,
    UnitSheetQuerySerializer,
    UnitSheetSerializer,
    AccountabilityReportSerializer,
    CurrentAccountEntrySerializer,
    EntryChangeSerializer,
    ReverseEntrySerializer,
)
from ..services.build_accountability_report import AccountabilityPages, AccountabilityReport, build_accountability_report
from ..services.build_administration_fee_report import AdministrationFeeReport, build_administration_fee_report
from ..services.build_unit_sheet import UnitSheet, build_unit_sheet
from ..services.delete_entry import delete_entry
from ..services.render_administration_fee_pdf import render_administration_fee_pdf
from ..services.render_unit_sheet_pdf import render_unit_sheet_pdf
from ..services.render_accountability_pdf import render_accountability_pdf
from ..services.reverse_entry import reverse_entry


@final
class CurrentAccountEntryViewSet(
    CompanyScopedViewSetMixin,
    DeferredJoinPaginationMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet[CurrentAccountEntry],
):
    """The statement: newest entries first (by registry). A manual entry can be changed or deleted (a deleted one
    leaves the statement and the balance, its row stays); an automatic one, a reversal and a reversed entry are only reversed."""

    queryset = CurrentAccountEntry.objects.select_related(
        "current_account__condominium", "batch", "entry_template", "cost_center", "unit", "reversal"
    ).order_by("-registry")
    serializer_class = CurrentAccountEntrySerializer
    filter_backends = (DjangoFilterBackend, QuerySearchFilter)
    search_fields = ("description",)
    filterset_class = CurrentAccountEntryFilter
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    @extend_schema(
        request=EntryChangeSerializer,
        responses=CurrentAccountEntrySerializer,
        operation_id="current_account_entries_partial_update",
    )
    def partial_update(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Change a manual entry: its kind, amount, template, sub-conta and description; the account's balance moves by the difference."""
        entry = self.get_object()
        serializer = EntryChangeSerializer(entry, data=request.data, partial=True, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        changed = serializer.save()
        return Response(self.get_serializer(changed).data)

    @extend_schema(responses={status.HTTP_204_NO_CONTENT: None}, operation_id="current_account_entries_destroy")
    def destroy(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Delete a manual entry: it is marked as deleted, leaves the statement, the reports and the balance, and its registry number stays."""
        delete_entry(self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        request=ReverseEntrySerializer,
        responses={status.HTTP_201_CREATED: CurrentAccountEntrySerializer},
        operation_id="current_account_entries_reverse",
    )
    @action(detail=True, methods=["post"])
    def reverse(self, request: Request, pk: str | None = None) -> Response:
        """Cancel this entry with the opposite entry."""
        entry = self.get_object()
        data = ReverseEntrySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        reversed_by = cast(User, request.user)  # IsAuthenticated: never anonymous here
        reversal = reverse_entry(
            entry, data.validated_data["reason"], data.validated_data["reversal_date"], reversed_by
        )
        return Response(self.get_serializer(reversal).data, status=status.HTTP_201_CREATED)

    def _accountability_report(self, request: Request, pages: AccountabilityPages | None = None) -> AccountabilityReport:
        """The month's accountability of a condominium of the user's company (another company's is a 404); `pages` for the screen."""
        query = AccountabilityQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        condominium = get_object_or_404(
            scope_to_company(Condominium.objects.all(), request.user), pk=query.validated_data["condominium"]
        )
        entries = self.get_queryset().filter(current_account__condominium=condominium)
        return build_accountability_report(condominium, query.validated_data["month"], entries, pages)

    @extend_schema(
        parameters=[AccountabilityQuerySerializer, AccountabilityPageQuerySerializer],
        responses=AccountabilityReportSerializer,
        operation_id="current_account_entries_accountability",
    )
    @action(detail=False, methods=["get"])
    def accountability(self, request: Request) -> Response:
        """Report: a condominium's month in the ledger, opening and closing balance, per sub-conta, with the entries; both lists come 10 per page by default (`?page_size=` up to 100)."""
        page_query = AccountabilityPageQuerySerializer(data=request.query_params)
        _ = page_query.is_valid(raise_exception=True)
        pages = AccountabilityPages(
            cost_centers=page_query.validated_data["cost_centers_page"],
            entries=page_query.validated_data["entries_page"],
            size=page_query.validated_data["page_size"],
        )
        return Response(AccountabilityReportSerializer(self._accountability_report(request, pages)).data)

    @extend_schema(
        parameters=[AccountabilityQuerySerializer],
        responses={(200, "application/pdf"): OpenApiTypes.BINARY},
        operation_id="current_account_entries_accountability_pdf",
    )
    @action(detail=False, methods=["get"], url_path="accountability/pdf")
    def accountability_pdf(self, request: Request) -> HttpResponse:
        """The same report as a PDF download."""
        report = self._accountability_report(request)
        company = getattr(request.user, "company", None)
        content = render_accountability_pdf(report, company.legal_name if company else "")
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="prestacao-de-contas-{report.condominium_code:04d}-{report.month:%Y-%m}.pdf"'
        )
        return response

    def _administration_fee_report(self, request: Request) -> AdministrationFeeReport:
        """The month's administration fee of the active condominiums of the user's company (another company's is a 404)."""
        query = AdministrationFeeQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        condominiums = scope_to_company(Condominium.objects.filter(active=True), request.user)
        if "condominium" in query.validated_data:
            chosen = get_object_or_404(condominiums, pk=query.validated_data["condominium"])
            condominiums = condominiums.filter(pk=chosen.pk)
        return build_administration_fee_report(query.validated_data["month"], condominiums, self.get_queryset())

    @extend_schema(
        parameters=[AdministrationFeeQuerySerializer],
        responses=AdministrationFeeReportSerializer,
        operation_id="current_account_entries_administration_fee",
    )
    @action(detail=False, methods=["get"], url_path="administration-fee")
    def administration_fee(self, request: Request) -> Response:
        """Report: what the administradora charges each condominium in a month, from its contract and its statement."""
        return Response(AdministrationFeeReportSerializer(self._administration_fee_report(request)).data)

    @extend_schema(
        parameters=[AdministrationFeeQuerySerializer],
        responses={(200, "application/pdf"): OpenApiTypes.BINARY},
        operation_id="current_account_entries_administration_fee_pdf",
    )
    @action(detail=False, methods=["get"], url_path="administration-fee/pdf")
    def administration_fee_pdf(self, request: Request) -> HttpResponse:
        """The same report as a PDF download."""
        report = self._administration_fee_report(request)
        company = getattr(request.user, "company", None)
        content = render_administration_fee_pdf(report, company.legal_name if company else "")
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="taxa-de-administracao-{report.month:%Y-%m}.pdf"'
        return response

    def _unit_sheet(self, request: Request) -> UnitSheet:
        """The unit's sheet for the period asked (default: the last 12 months); another company's unit is a 404."""
        query = UnitSheetQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        unit = get_object_or_404(
            scope_to_company(Unit.objects.select_related("condominium", "block"), request.user), pk=query.validated_data["unit"]
        )
        return build_unit_sheet(unit, query.validated_data["from_month"], query.validated_data["to_month"], timezone.localdate())

    @extend_schema(
        parameters=[UnitSheetQuerySerializer],
        responses=UnitSheetSerializer,
        operation_id="current_account_entries_unit_sheet",
    )
    @action(detail=False, methods=["get"], url_path="unit-sheet")
    def unit_sheet(self, request: Request) -> Response:
        """Report: one page about a unit — its data and people, its boletos and the entries of its account."""
        return Response(UnitSheetSerializer(self._unit_sheet(request)).data)

    @extend_schema(
        parameters=[UnitSheetQuerySerializer],
        responses={(200, "application/pdf"): OpenApiTypes.BINARY},
        operation_id="current_account_entries_unit_sheet_pdf",
    )
    @action(detail=False, methods=["get"], url_path="unit-sheet/pdf")
    def unit_sheet_pdf(self, request: Request) -> HttpResponse:
        """The same sheet as a PDF download."""
        sheet = self._unit_sheet(request)
        company = getattr(request.user, "company", None)
        content = render_unit_sheet_pdf(sheet, company.legal_name if company else "")
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="ficha-{sheet.condominium_code:04d}-{slugify(sheet.unit_name) or "unidade"}.pdf"'
        )
        return response
