from typing import Any, final, override

from rest_framework import serializers

from apps.core.infrastructure.scoping import request_company
from apps.core.serializers import ModelRulesMixin

from ..models import CurrentAccountEntry, EntryBatch
from ..services.post_entries import post_entries
from ..services.post_entry import post_entry
from ..services.update_entry import update_entry


class CurrentAccountEntrySerializer(ModelRulesMixin, serializers.ModelSerializer[CurrentAccountEntry]):
    """A line of the statement; only a manual entry is written here (the others come from services)."""

    condominium = serializers.UUIDField(source="current_account.condominium_id", read_only=True)
    condominium_name = serializers.CharField(source="current_account.condominium.name", read_only=True)
    entry_template_name = serializers.CharField(source="entry_template.name", read_only=True)
    cost_center_name = serializers.CharField(source="cost_center.name", read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)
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
            "batch_origin",
            "batch_date",
            "entry_template",
            "entry_template_name",
            "cost_center",
            "cost_center_name",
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
        # Left out, the date is the batch's and the competence is the first day of its month (spec 073).
        extra_kwargs = {"entry_date": {"required": False}, "competence_month": {"required": False}}

    def get_is_reversed(self, entry: CurrentAccountEntry) -> bool:
        return hasattr(entry, "reversal")

    @override
    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        batch = attrs.get("batch")
        if batch is not None:
            attrs.setdefault("entry_date", batch.batch_date)
            attrs.setdefault("competence_month", attrs["entry_date"].replace(day=1))
        return super().validate(attrs)

    @override
    def create(self, validated_data: dict[str, Any]) -> CurrentAccountEntry:
        user = self.context["request"].user
        entry = CurrentAccountEntry(company=request_company(self), created_by=user, **validated_data)
        return post_entry(entry)


class EntryChangeSerializer(ModelRulesMixin, serializers.ModelSerializer[CurrentAccountEntry]):
    """What the staff can change in a manual entry: its kind, amount, template, sub-conta and description."""

    @final
    class Meta:
        model = CurrentAccountEntry
        fields = ("kind", "amount", "entry_template", "cost_center", "description")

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
            "unit",
            "kind",
            "amount",
            "description",
            "justification",
        )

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
        entries = [
            CurrentAccountEntry(company=batch.company, created_by=user, **line)
            for line in validated_data["entries"]
        ]
        return post_entries(entries)
