from typing import TYPE_CHECKING

from django.core.exceptions import NON_FIELD_ERRORS

from apps.core.models.rules import ModelRules, rule
from apps.finance.errors import CurrentAccountEntryError

if TYPE_CHECKING:
    from apps.finance.models.current_account_entry import (
        CurrentAccountEntry,  # noqa: F401
    )


class EntryChangeRules(ModelRules["CurrentAccountEntry"]):
    """What a saved entry needs to be changed or deleted (spec 073): a manual one that is still standing.

    An automatic entry belongs to a payable or a boleto, a reversal pairs with the entry it cancels, and an entry
    that has been reversed has its pair: for all of them the way out is the reversal.
    """

    @rule("origin", CurrentAccountEntryError.CHANGE_NOT_MANUAL)
    def entry_is_not_manual(self) -> bool:
        entry = self.instance
        return entry.origin != entry.Origin.MANUAL

    @rule("reversal_of", CurrentAccountEntryError.CHANGE_IS_A_REVERSAL)
    def entry_is_a_reversal(self) -> bool:
        return self.instance.reversal_of_id is not None

    @rule(NON_FIELD_ERRORS, CurrentAccountEntryError.CHANGE_ALREADY_REVERSED)
    def entry_has_a_reversal(self) -> bool:
        entry = self.instance
        return type(entry).all_objects.filter(reversal_of_id=entry.pk).exists()

    @rule(NON_FIELD_ERRORS, CurrentAccountEntryError.CHANGE_ALREADY_DELETED)
    def entry_is_deleted(self) -> bool:
        return self.instance.is_archived
