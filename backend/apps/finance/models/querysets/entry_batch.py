from decimal import Decimal
from typing import TYPE_CHECKING

from django.db import models
from django.db.models import Count, DecimalField, F, IntegerField, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce

if TYPE_CHECKING:
    # Used only in the string generic argument below: ruff cannot see it, hence the noqa.
    from apps.finance.models.entry_batch import EntryBatch  # noqa: F401

MONEY = DecimalField(max_digits=14, decimal_places=2)


class EntryBatchQuerySet(models.QuerySet["EntryBatch"]):
    def with_entry_summary(self) -> "EntryBatchQuerySet":
        """Annotate each batch with `entries_count`, `credit_total`, `debit_total` and `balance` (credits minus debits) of its
        entries that are not deleted (spec 073, R15).

        Correlated subqueries rather than a join aggregate: the `?condominium=` filter joins the entries too, and a second join
        would multiply the sums (and a filtered list would summarize only part of the batch).
        """
        from apps.finance.models.current_account_entry import CurrentAccountEntry

        live = CurrentAccountEntry.objects.filter(batch=OuterRef("pk")).order_by().values("batch")

        def total_of(kind: str) -> Coalesce:
            subquery = Subquery(live.filter(kind=kind).annotate(total=Sum("amount")).values("total"), output_field=MONEY)
            return Coalesce(subquery, Decimal(0), output_field=MONEY)

        return self.annotate(
            entries_count=Coalesce(Subquery(live.annotate(count=Count("pk")).values("count"), output_field=IntegerField()), 0),
            credit_total=total_of(CurrentAccountEntry.Kind.CREDIT),
            debit_total=total_of(CurrentAccountEntry.Kind.DEBIT),
        ).annotate(balance=F("credit_total") - F("debit_total"))
