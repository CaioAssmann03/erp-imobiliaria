from collections.abc import Mapping
from typing import Any

from django.db import transaction

from apps.finance.models import CurrentAccount, CurrentAccountEntry
from apps.finance.services.ensure_cost_center import ensure_cost_center


@transaction.atomic
def update_entry(entry: CurrentAccountEntry, changes: Mapping[str, Any]) -> CurrentAccountEntry:
    """Change a manual entry and move the balance of its account by the difference, in one transaction.

    The account row is locked first, as `post_entry` does, and the stored entry is read again under the lock so the
    rules (a manual entry, not reversed, not deleted) judge what is really there. A `catalog_item` among the changes
    is the sub-conta by its catalog item: the condominium's own one, created now when it has none (spec 073).
    """
    account = CurrentAccount.objects.select_for_update().get(pk=entry.current_account_id)
    stored = CurrentAccountEntry.all_objects.select_for_update().get(pk=entry.pk)
    previous_effect = stored.signed_amount
    for field_name, value in changes.items():
        if field_name != "catalog_item":
            setattr(stored, field_name, value)
    catalog_item = changes.get("catalog_item")
    if catalog_item is not None:
        stored.cost_center = ensure_cost_center(account.condominium, catalog_item)
    stored.full_clean()
    with stored.unlocked_for_change():
        stored.save()
    account.balance += stored.signed_amount - previous_effect
    account.save(update_fields=["balance", "updated_at"])
    return stored
