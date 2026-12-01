from django.db import transaction
from django.utils import timezone

from apps.finance.models import CurrentAccount, CurrentAccountEntry


@transaction.atomic
def delete_entry(entry: CurrentAccountEntry) -> CurrentAccountEntry:
    """Mark a manual entry as deleted and take its amount out of the balance of its account, in one transaction.

    The row stays, with its registry number: it only leaves the statement, the reports and the balance.
    """
    account = CurrentAccount.objects.select_for_update().get(pk=entry.current_account_id)
    stored = CurrentAccountEntry.all_objects.select_for_update().get(pk=entry.pk)
    stored.validate_changeable()
    with stored.unlocked_for_change():
        stored.deleted_at = timezone.now()
        stored.save(update_fields=["deleted_at", "updated_at"])
    account.balance -= stored.signed_amount
    account.save(update_fields=["balance", "updated_at"])
    return stored
