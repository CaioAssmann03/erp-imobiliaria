from typing import Any, final, override

from rest_framework import serializers

from apps.core.infrastructure.scoping import CompanyScopedPrimaryKeyRelatedField, request_company
from apps.core.serializers import ModelRulesMixin

from ..models import CostCenterCatalogItem, CurrentAccountEntry, EntryBatch
from ..services.post_entries import post_entries
from ..services.post_entry import post_entry
from ..services.update_entry import update_entry


def catalog_item_field() -> CompanyScopedPrimaryKeyRelatedField:
    """The sub-conta by its catalog item (the administradora's standard): the server finds or creates the condominium's own."""
    return CompanyScopedPrimaryKeyRelatedField(
        queryset=CostCenterCatalogItem.objects.all(), required=False, write_only=True
    )


def build_entry(company: Any, user: Any, line: dict[str, Any]) -> CurrentAccountEntry:
    """The (unsaved) manual entry of a validated line; its `catalog_item`, when given, is resolved when it is posted."""
    fields = dict(line)
    catalog_item = fields.pop("catalog_item", None)
    entry = CurrentAccountEntry(company=company, created_by=user, **fields)
    entry.catalog_item = catalog_item
    return entry


class CurrentAccountEntrySerializer(ModelRulesMixin, serializers.ModelSerializer[CurrentAccountEntry]):
    """A line of the statement; only a manual entry is written here (the others come from services).

    The sub-conta is written either as `cost_center` or as `catalog_item` (which wins when both come).
    """

    catalog_item = catalog_item_field()
    condominium = serializers.UUIDField(source="current_account.condominium_id", read_only=True)
    condominium_name = serializers.CharField(source="current_account.condominium.name", read_only=True)
    entry_template_name = serializers.CharField(source="entry_template.name", read_only=True)
    cost_center_name = serializers.CharField(source="cost_center.name", read_only=True)
    cost_center_code = serializers.IntegerField(source="cost_center.code", read_only=True)
    cost_center_catalog_item = serializers.UUIDField(source="cost_center.catalog_item_id", read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)
    batch_number = serializers.IntegerField(source="batch.number", read_only=True)
    batch_origin = serializers.CharField(source="batch.origin", read_only=True)
    batch_date = serializers.DateField(source="batch.batch_date", read_only=True)
    is_reversed = serializers.SerializerMethodField()

    @final
    class Meta:
        model = CurrentAccountEntry
        fields = (
            "id",
            "company",
            "registry",
            "current_account",
            "condominium",
            "condominium_name",
            "batch",
            "batch_number",
            "batch_origin",
            "batch_date",
            "entry_template",
            "entry_template_name",
            "cost_center",
            "catalog_item",
            "cost_center_name",
            "cost_center_code",
            "cost_center_catalog_item",
            "unit",
            "unit_name",
            "entry_date",
            "competence_month",
            "kind",
            "amount",
            "description",
            "justification",
            "origin",
            "account_payable",
            "billing_document_item",
            "reversal_of",
            "is_reversed",
            "created_by",
            "created_at",
        )
        read_only_fields = (
            "id",
            "company",
            "registry",
            "origin",
            "account_payable",
            "billing_document_item",
            "reversal_of",
            "created_by",
            "created_at",
        )
        # Left out, the date is the batch's and the competence is the first day of its month; the sub-conta comes
        # as `cost_center` or `catalog_item` (spec 073).
        extra_kwargs = {
            "entry_date": {"required": False},
            "competence_month": {"required": False},
            "cost_center": {"required": False},
        }

    def get_is_reversed(self, entry: CurrentAccountEntry) -> bool:
        return hasattr(entry, "reversal")

    @override
    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        batch = attrs.get("batch")
        if batch is not None:
            attrs.setdefault("entry_date", batch.batch_date)
            attrs.setdefault("competence_month", attrs["entry_date"].replace(day=1))
        if attrs.get("catalog_item") is not None:
            _ = attrs.pop("cost_center", None)
        elif "cost_center" not in attrs:
            self._fail_required("catalog_item")
        return super().validate(attrs)

    def _fail_required(self, field_name: str) -> None:
        """The usual `required` error (message and code) of a field this serializer leaves optional."""
        try:
            self.fields[field_name].fail("required")
        except serializers.ValidationError as error:
            raise serializers.ValidationError({field_name: error.detail}) from error

    @override
    def create(self, validated_data: dict[str, Any]) -> CurrentAccountEntry:
        user = self.context["request"].user
        return post_entry(build_entry(request_company(self), user, validated_data))


class EntryChangeSerializer(ModelRulesMixin, serializers.ModelSerializer[CurrentAccountEntry]):
    """What the staff can change in a manual entry: its kind, amount, template, sub-conta (by its catalog item) and description."""

    catalog_item = catalog_item_field()

    @final
    class Meta:
        model = CurrentAccountEntry
        fields = ("kind", "amount", "entry_template", "catalog_item", "description")

    @override
    def update(self, instance: CurrentAccountEntry, validated_data: dict[str, Any]) -> CurrentAccountEntry:
        return update_entry(instance, validated_data)


class ReverseEntrySerializer(serializers.Serializer[dict[str, Any]]):
    """Why and when an entry is reversed."""

    reason = serializers.CharField()
    reversal_date = serializers.DateField()


class BatchEntryLineSerializer(CurrentAccountEntrySerializer):
    """One line of a batch: the same manual entry, its batch coming from the URL (`context["batch"]`).

    The line has no date nor competence: the entry takes the batch's day and the first day of its month.
    """

    @final
    class Meta:
        model = CurrentAccountEntry
        fields = (
            "current_account",
            "entry_template",
            "cost_center",
            "catalog_item",
            "unit",
            "kind",
            "amount",
            "description",
            "justification",
        )
        extra_kwargs = {"cost_center": {"required": False}}

    @override
    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        return super().validate({**attrs, "batch": self.context["batch"]})


class BatchEntriesSerializer(serializers.Serializer[list[CurrentAccountEntry]]):
    """Several manual entries posted into one batch, all or none."""

    entries = BatchEntryLineSerializer(many=True, allow_empty=False)

    @override
    def create(self, validated_data: dict[str, Any]) -> list[CurrentAccountEntry]:
        batch: EntryBatch = self.context["batch"]
        user = self.context["request"].user
        entries = [build_entry(batch.company, user, line) for line in validated_data["entries"]]
        return post_entries(entries)
