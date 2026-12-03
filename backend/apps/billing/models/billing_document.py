from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, ClassVar, final, override

from django.db import models
from django.db.models import Q

from apps.billing.errors import BillingDocumentError
from apps.billing.models.condominium_billing_rules import CondominiumBillingRules
from apps.billing.models.querysets import BillingDocumentQuerySet
from apps.billing.models.rules import BillingDocumentRules
from apps.condominiums.models import Unit
from apps.core.infrastructure.validators import (
    validate_first_day_of_month,
    validate_percentage,
)
from apps.core.models.base import BaseModel
from apps.finance.errors import FinanceValidatorError
from apps.finance.validators import validate_positive_amount
from apps.persons.models import Person

CENT = Decimal("0.01")

if TYPE_CHECKING:
    from uuid import UUID

    from django.db.models.fields.related_descriptors import RelatedManager

    from .billing_document_delivery import BillingDocumentDelivery
    from .billing_document_item import BillingDocumentItem
    from .billing_document_registration import BillingDocumentRegistration


@final
class BillingDocument(BaseModel):
    """The boleto of a unit (the monthly one, or an extra) as a business record (the PDF's *DocumentoCobranca*).

    The bank or gateway fields (our number, digitable line, barcode) are not here: they change on every
    reissue. The late-payment and discount terms are copied from the condominium's rules at issuance,
    so changing the rules later does not alter a boleto already issued.
    """

    class Status(models.TextChoices):
        ISSUED = ("issued", "Issued")
        REGISTERED = ("registered", "Registered")
        PAID = ("paid", "Paid")
        CANCELLED = ("cancelled", "Cancelled")

    class Kind(models.TextChoices):
        MONTHLY = ("monthly", "Monthly")
        EXTRA = ("extra", "Extra")

    class SlipState(models.TextChoices):
        """What the payer holds for this document: it decides what its PDF prints (spec 076). Derived, not stored."""

        DRAFT = ("draft", "Draft")
        PAYABLE = ("payable", "Payable")
        # The gateway cancelled the boleto and there is no second copy yet.
        SLIP_CANCELLED = ("slip_cancelled", "Boleto cancelled")
        CANCELLED = ("cancelled", "Cancelled")

    # Overdue is derived from the due date (`overdue_on`), not stored.
    AWAITING_PAYMENT_STATUSES: ClassVar[tuple[str, ...]] = (
        Status.ISSUED,
        Status.REGISTERED,
    )
    ALLOWED_NEXT_STATUSES: ClassVar[dict[str, tuple[str, ...]]] = {
        Status.ISSUED: (Status.REGISTERED, Status.CANCELLED),
        Status.REGISTERED: (Status.PAID, Status.CANCELLED),
        Status.PAID: (),
        Status.CANCELLED: (),
    }

    if TYPE_CHECKING:
        items: "RelatedManager[BillingDocumentItem]"
        registrations: "RelatedManager[BillingDocumentRegistration]"

    unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="billing_documents"
    )
    payer = models.ForeignKey(
        Person, on_delete=models.PROTECT, related_name="billing_documents"
    )
    reference_month = models.DateField(validators=[validate_first_day_of_month])
    competence_month = models.DateField(validators=[validate_first_day_of_month])
    due_date = models.DateField()
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[validate_positive_amount]
    )
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.ISSUED
    )
    # The monthly issuance makes one per unit and month; an extra is a standalone boleto outside it (spec 054).
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.MONTHLY)

    discount_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, validators=[validate_percentage]
    )
    discount_days = models.PositiveSmallIntegerField(default=0)
    late_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    initial_late_fee_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    initial_late_fee_days = models.PositiveSmallIntegerField(null=True, blank=True)
    interest_calculation = models.CharField(
        max_length=12, choices=CondominiumBillingRules.InterestCalculation.choices
    )
    interest_grace_days = models.PositiveSmallIntegerField(default=0)
    # 0 when the condominium had no late interest rate in force on the due date.
    monthly_interest_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, validators=[validate_percentage]
    )

    company_lookup = "unit__condominium__company"

    objects = BillingDocumentQuerySet.as_manager()

    class Meta:
        verbose_name = "Billing Document"
        verbose_name_plural = "Billing Documents"
        ordering = ("-reference_month", "unit__condominium__code", "unit__name")
        indexes = (models.Index(fields=("-reference_month",), name="billing_document_month_idx"),)
        constraints = (
            models.UniqueConstraint(
                fields=("unit", "reference_month"),
                condition=~Q(status="cancelled") & Q(kind="monthly"),
                name="billing_document_unique_reference_month_per_unit",
                violation_error_message=BillingDocumentError.REFERENCE_MONTH_DUPLICATE_FOR_UNIT.message,
                violation_error_code=BillingDocumentError.REFERENCE_MONTH_DUPLICATE_FOR_UNIT.value,
            ),
            models.CheckConstraint(
                name="billing_document_amount_positive",
                condition=Q(amount__gt=0),
                violation_error_message=FinanceValidatorError.AMOUNT_NOT_POSITIVE.message,
                violation_error_code=FinanceValidatorError.AMOUNT_NOT_POSITIVE.value,
            ),
        )

    def fee_amount(self) -> Decimal:
        """What the document charges for the administradora itself (the registration fee), never a condominium's."""
        return sum(
            (item.amount for item in self.items.all() if item.credits_company),
            Decimal(0),
        )

    def discountable_amount(self) -> Decimal:
        """The part the early-payment discount applies to: the items of the condominium, never the fee."""
        return self.amount - self.fee_amount()

    def early_payment_discount(self) -> Decimal:
        """What the discount takes off a payment made in time, rounded to the cent."""
        return (self.discountable_amount() * self.discount_percentage / 100).quantize(CENT, rounding=ROUND_HALF_UP)

    def charges_late_payment(self) -> bool:
        return self.late_fee_percentage > 0 or self.monthly_interest_percentage > 0

    def amounts_received(self, paid_amount: Decimal, paid_on: date, boleto_due_date: date) -> "dict[UUID, Decimal] | None":
        """What each item received of a payment, by item id, adding up to `paid_amount`; `None` when the value cannot be
        explained and staff must look at it (spec 078).

        The document's own amount; that amount less the early-payment discount, taken in proportion from the items of
        the condominium (the gateway checks the deadline); or more than it, after the boleto's due date, when the
        document charges a fine or interest: the excess is added in proportion to every item, the fee included.
        """
        items = list(self.items.all())
        discount = self.early_payment_discount()
        if paid_amount == self.amount:
            return {item.pk: item.amount for item in items}
        if discount > 0 and paid_amount == self.amount - discount:
            discounted = [item for item in items if not item.credits_company]
            return {item.pk: item.amount for item in items} | _spread_in_proportion(-discount, discounted)
        if paid_amount > self.amount and paid_on > boleto_due_date and self.charges_late_payment():
            return _spread_in_proportion(paid_amount - self.amount, items)
        return None

    def is_overdue_on(self, reference_date: date) -> bool:
        return (
            self.status in self.AWAITING_PAYMENT_STATUSES
            and self.due_date < reference_date
        )

    @property
    def active_registration(self) -> "BillingDocumentRegistration | None":
        """The registration of the boleto the payer holds now; `active_registrations` is the view's prefetch of it."""
        prefetched = getattr(self, "active_registrations", None)
        if prefetched is not None:
            return prefetched[0] if prefetched else None
        from .billing_document_registration import (
            BillingDocumentRegistration,  # circular at import time
        )

        return self.registrations.filter(
            status=BillingDocumentRegistration.Status.ACTIVE
        ).first()

    @property
    def slip_state(self) -> "BillingDocument.SlipState":
        """A paid document keeps its boleto (`payable`); a registered one that lost it is `slip_cancelled`."""
        if self.status == self.Status.CANCELLED:
            return self.SlipState.CANCELLED
        if self.active_registration is not None:
            return self.SlipState.PAYABLE
        if self.status == self.Status.REGISTERED:
            return self.SlipState.SLIP_CANCELLED
        return self.SlipState.DRAFT

    @property
    def latest_delivery(self) -> "BillingDocumentDelivery | None":
        """The latest e-mail of the active registration: the one that carried the boleto the payer holds now."""
        registration = self.active_registration
        if registration is None:
            return None
        return max(
            registration.deliveries.all(),
            key=lambda delivery: delivery.created_at,
            default=None,
        )

    @override
    def clean(self) -> None:
        BillingDocumentRules(self).validate()

    @override
    def __str__(self) -> str:
        return f"{self.unit} - {self.reference_month:%Y-%m}"


def _spread_in_proportion(difference: Decimal, items: "list[BillingDocumentItem]") -> "dict[UUID, Decimal]":
    """Each item's amount plus its part of `difference`, in proportion to the amounts (a discount line keeps its sign).

    Parts are rounded half-up to the cent and the leftover goes to the largest item (the first of them on a tie), so the
    results add up to the items' total plus `difference`. The items' total must not be zero.
    """
    total = sum((item.amount for item in items), Decimal(0))
    parts = {item.pk: (difference * item.amount / total).quantize(CENT, rounding=ROUND_HALF_UP) for item in items}
    largest = max(items, key=lambda item: abs(item.amount))
    parts[largest.pk] += difference - sum(parts.values(), Decimal(0))
    return {item.pk: item.amount + parts[item.pk] for item in items}
