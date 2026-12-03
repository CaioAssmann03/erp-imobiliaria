from typing import Any, final, override

from rest_framework import serializers

from apps.core.infrastructure.scoping import request_company
from apps.core.serializers import ModelRulesMixin

from ..models import EntryBatch


class EntryBatchSerializer(ModelRulesMixin, serializers.ModelSerializer[EntryBatch]):
    """A batch of ledger entries.

    `entries_count`, `credit_total`, `debit_total` and `balance` (credits minus debits) summarize the entries of the batch that
    are not deleted (spec 073, R15). The list and the detail annotate them; a batch just created or changed is read again.
    """

    entries_count = serializers.IntegerField(read_only=True)
    credit_total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    debit_total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    @final
    class Meta:
        model = EntryBatch
        fields = (
            "id",
            "company",
            "number",
            "batch_date",
            "origin",
            "cash_number",
            "entries_count",
            "credit_total",
            "debit_total",
            "balance",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "company", "created_at", "updated_at")
        extra_kwargs = {"number": {"required": False}}
        # DRF would require `number` for its own unique-together check; the model constraints run in `ModelRulesMixin`.
        validators = ()

    @override
    def create(self, validated_data: dict[str, Any]) -> EntryBatch:
        return EntryBatch.objects.create(company=request_company(self), **validated_data)

    @override
    def to_representation(self, instance: EntryBatch) -> Any:
        if not hasattr(instance, "entries_count"):
            # Made or changed through this serializer, so it was not annotated: read it again with its summary.
            instance = EntryBatch.objects.with_entry_summary().get(pk=instance.pk)
        return super().to_representation(instance)


class EntryBatchNextNumberQuerySerializer(serializers.Serializer[dict[str, Any]]):
    """`?batch_date=`: the day of the batch the next number is asked for (its month decides it)."""

    batch_date = serializers.DateField()


class EntryBatchNextNumberSerializer(serializers.Serializer[dict[str, int]]):
    """The number a batch of that month gets when its number is left out (spec 073, R16)."""

    number = serializers.IntegerField(read_only=True)
