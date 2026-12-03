from django.db import transaction

from apps.finance.models import CurrentAccount, CurrentAccountEntry
from apps.finance.services.ensure_cost_center import ensure_cost_center


@transaction.atomic
def post_entry(entry: CurrentAccountEntry) -> CurrentAccountEntry:
    """Post a ledger entry and move the balance of its account in the same transaction.

    An entry that names its sub-conta by the catalog item (`entry.catalog_item`) gets the condominium's own
    sub-conta of that item, created now when the condominium has none (spec 073).
    """
    account = CurrentAccount.objects.select_for_update().get(
        pk=entry.current_account_id
    )
    entry.current_account = account
    if entry.catalog_item is not None:
        entry.cost_center = ensure_cost_center(account.condominium, entry.catalog_item)
    entry.full_clean()
    entry.save()
    account.balance += entry.signed_amount
    account.save(update_fields=["balance", "updated_at"])
    return entry
