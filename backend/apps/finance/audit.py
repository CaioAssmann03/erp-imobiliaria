from apps.core.infrastructure.audit import register_audited

from .models import (
    AccountPayable,
    BankAccount,
    CompanyEntry,
    CostCenter,
    CostCenterCatalogItem,
    CurrentAccountEntry,
    EntryBatch,
    EntryTemplate,
    PaymentReceipt,
    Supplier,
)


def register() -> None:
    """The registries; bank data is logged as changed, never with its value (like personal data)."""
    register_audited(CostCenter)
    register_audited(CostCenterCatalogItem)
    register_audited(EntryTemplate)
    register_audited(BankAccount, masked_fields=("branch", "account_number", "pix_key"))
    register_audited(Supplier, masked_fields=("bank_code", "branch", "account_number", "pix_key"))
    # Editable money records keep their history here: every change of amount or due date, with the actor.
    register_audited(AccountPayable)
    register_audited(EntryBatch)
    # A manual entry can be changed or deleted (spec 073): who did it and what it was before (not its creation: see the model).
    register_audited(CurrentAccountEntry)
    # Who attached and who deleted a proof of payment.
    register_audited(PaymentReceipt)
    # The administradora's own credits (the registration fee).
    register_audited(CompanyEntry)
