"""A payment with the early-payment discount, or late with fine and interest, is posted by what was received (spec 078).

The `document` fixture charges 400.00 + 50.00 with a 5 % discount, a 2 % fine and 1 % monthly interest, due 2026-10-10.
"""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from apps.finance.models import CompanyEntry, CostCenter, CurrentAccountEntry, EntryTemplate

from ..models import BillingDocument, BillingDocumentRegistration, CondominiumBillingRules, GatewayAccount, GatewayEvent
from ..services.create_billing_document import NewBillingDocumentItem, create_billing_document
from ..services.process_gateway_event import process_gateway_event
from .test_gateway_webhook import make_event, received

pytestmark = pytest.mark.django_db

ON_TIME = "2026-10-06"
LATE = "2026-10-20"


@pytest.fixture
def account(document: BillingDocument) -> GatewayAccount:
    return GatewayAccount.objects.create(
        company=document.unit.condominium.company, api_key="k", webhook_token="t", status=GatewayAccount.Status.ACTIVE
    )


def register(document: BillingDocument, account: GatewayAccount) -> None:
    _ = BillingDocumentRegistration.objects.create(
        document=document, gateway_account=account, registered_due_date=document.due_date, gateway_payment_id="pay_1"
    )
    document.status = BillingDocument.Status.REGISTERED
    document.save()


def pay(document: BillingDocument, account: GatewayAccount, value: str, paid_on: str) -> GatewayEvent:
    return process_gateway_event(make_event(account, received(document, value=float(value), paymentDate=paid_on)))


def credits() -> list[Decimal]:
    entries = CurrentAccountEntry.objects.order_by("billing_document_item__position")
    return [entry.amount if entry.kind == entry.Kind.CREDIT else -entry.amount for entry in entries]


def assert_not_posted(document: BillingDocument, event: GatewayEvent) -> None:
    document.refresh_from_db()
    assert (event.outcome, event.reason) == (GatewayEvent.Outcome.UNPROCESSED, "amount_mismatch")
    assert document.status == BillingDocument.Status.REGISTERED
    assert not CurrentAccountEntry.objects.exists() and not CompanyEntry.objects.exists()


def test_the_discount_is_taken_from_each_item_in_proportion(document: BillingDocument, account: GatewayAccount) -> None:
    register(document, account)

    event = pay(document, account, "427.50", ON_TIME)

    document.refresh_from_db()
    assert event.outcome == GatewayEvent.Outcome.PROCESSED
    assert document.status == BillingDocument.Status.PAID
    assert credits() == [Decimal("380.00"), Decimal("47.50")]
    assert document.payment.amount == Decimal("427.50")


def test_late_charges_are_added_to_each_item_in_proportion(document: BillingDocument, account: GatewayAccount) -> None:
    register(document, account)

    event = pay(document, account, "459.90", LATE)

    assert event.outcome == GatewayEvent.Outcome.PROCESSED
    assert credits() == [Decimal("408.80"), Decimal("51.10")]


def test_the_leftover_cent_goes_to_the_largest_item(document: BillingDocument, account: GatewayAccount) -> None:
    register(document, account)

    _ = pay(document, account, "450.01", LATE)

    assert credits() == [Decimal("400.01"), Decimal("50.00")]


@pytest.mark.parametrize(
    ("value", "paid_on"),
    [("427.49", ON_TIME), ("400.00", ON_TIME), ("459.90", ON_TIME), ("459.90", "2026-10-10")],
)
def test_a_value_that_cannot_be_explained_stays_with_staff(
    document: BillingDocument, account: GatewayAccount, value: str, paid_on: str
) -> None:
    register(document, account)

    assert_not_posted(document, pay(document, account, value, paid_on))


@pytest.fixture
def document_with_fee(  # type: ignore[no-untyped-def]
    billing_rules: CondominiumBillingRules, new_document, cost_center: CostCenter, entry_template: EntryTemplate
) -> BillingDocument:
    return create_billing_document(
        new_document(
            items=(
                NewBillingDocumentItem("Taxa condominial", cost_center, entry_template, Decimal("100.00")),
                NewBillingDocumentItem("TARIFA BANCO", None, None, Decimal("3.90")),
            )
        )
    )


def test_the_registration_fee_never_gets_the_discount(document_with_fee: BillingDocument) -> None:
    document = document_with_fee
    account = GatewayAccount.objects.create(
        company=document.unit.condominium.company, api_key="k", webhook_token="t", status=GatewayAccount.Status.ACTIVE
    )
    register(document, account)

    _ = pay(document, account, "98.90", ON_TIME)

    assert credits() == [Decimal("95.00")]
    assert CompanyEntry.objects.get().amount == Decimal("3.90")


def test_the_fee_share_of_the_late_charges_goes_to_the_administradora(document_with_fee: BillingDocument) -> None:
    document = document_with_fee
    account = GatewayAccount.objects.create(
        company=document.unit.condominium.company, api_key="k", webhook_token="t", status=GatewayAccount.Status.ACTIVE
    )
    register(document, account)

    _ = pay(document, account, "114.29", LATE)

    assert credits() == [Decimal("110.00")]
    assert CompanyEntry.objects.get().amount == Decimal("4.29")


def test_a_discount_line_keeps_its_sign_and_shrinks_with_the_rest(  # type: ignore[no-untyped-def]
    billing_rules: CondominiumBillingRules, new_document, cost_center: CostCenter, entry_template: EntryTemplate
) -> None:
    document = create_billing_document(
        new_document(
            items=(
                NewBillingDocumentItem("Taxa condominial", cost_center, entry_template, Decimal("500.00")),
                NewBillingDocumentItem("Abatimento", cost_center, entry_template, Decimal("-100.00")),
            )
        )
    )
    account = GatewayAccount.objects.create(
        company=document.unit.condominium.company, api_key="k", webhook_token="t", status=GatewayAccount.Status.ACTIVE
    )
    register(document, account)

    _ = pay(document, account, "380.00", ON_TIME)

    assert credits() == [Decimal("475.00"), Decimal("-95.00")]
