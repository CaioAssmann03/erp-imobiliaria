"""Changing a manual entry (spec 073, R8, R10 and R11): the balance follows it, and only a manual entry still standing changes."""

import datetime
from decimal import Decimal
from typing import Any

import pytest
from auditlog.models import LogEntry
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User

from ..models import CostCenter, CostCenterCatalogItem, CurrentAccount, CurrentAccountEntry, EntryTemplate
from ..services.delete_entry import delete_entry
from ..services.post_entry import post_entry
from ..services.reverse_entry import reverse_entry
from ..services.settle_account_payable import AccountPayablePayment, settle_account_payable
from ..services.update_entry import update_entry
from .base import body, errors

pytestmark = pytest.mark.django_db

DETAIL = "current-account-entry-detail"
CREDIT = CurrentAccountEntry.Kind.CREDIT
DEBIT = CurrentAccountEntry.Kind.DEBIT


def refusal(entry: CurrentAccountEntry, field: str) -> str | None:
    """The code with which `update_entry` refuses the entry, on `field`."""
    with pytest.raises(ValidationError) as error:
        _ = update_entry(entry, {"amount": Decimal("1.00")})
    return error.value.error_dict[field][0].code


def automatic_entry(make_account: Any, staff_user: User) -> CurrentAccountEntry:
    _ = settle_account_payable(
        make_account(), AccountPayablePayment(datetime.date(2026, 10, 18), Decimal("1250.00"), "pix", staff_user)
    )
    return CurrentAccountEntry.objects.get(origin=CurrentAccountEntry.Origin.AUTOMATIC_PAYABLE)


# ----- the balance follows the change (R8) -----


def test_a_new_amount_moves_the_balance_by_the_difference(make_entry: Any, current_account: CurrentAccount) -> None:
    entry = post_entry(make_entry(kind=DEBIT, amount=Decimal("100.00")))

    changed = update_entry(entry, {"amount": Decimal("150.00")})

    current_account.refresh_from_db()
    assert changed.amount == Decimal("150.00")
    assert current_account.balance == Decimal("-150.00")
    assert current_account.balance == current_account.recalculated_balance()


def test_a_new_kind_moves_the_balance_by_twice_the_amount(make_entry: Any, current_account: CurrentAccount) -> None:
    entry = post_entry(make_entry(kind=CREDIT, amount=Decimal("100.00")))

    _ = update_entry(entry, {"kind": DEBIT})

    current_account.refresh_from_db()
    assert current_account.balance == Decimal("-100.00")
    assert current_account.balance == current_account.recalculated_balance()


def test_the_template_the_sub_conta_and_the_description_change_and_the_balance_stays(
    make_entry: Any, current_account: CurrentAccount
) -> None:
    entry = post_entry(make_entry(kind=CREDIT, amount=Decimal("100.00")))
    other_center = CostCenter.objects.create(condominium=current_account.condominium, name="Obras")
    other_template = EntryTemplate.objects.create(cost_center=other_center, name="REC Obras")

    changed = update_entry(
        entry, {"entry_template": other_template, "cost_center": other_center, "description": "Taxa de obras"}
    )

    current_account.refresh_from_db()
    stored = CurrentAccountEntry.objects.get(pk=changed.pk)
    assert (stored.entry_template, stored.cost_center, stored.description) == (other_template, other_center, "Taxa de obras")
    assert current_account.balance == Decimal("100.00")


def test_a_blank_description_becomes_the_name_of_the_template(make_entry: Any, entry_template: EntryTemplate) -> None:
    entry = post_entry(make_entry(description="Taxa de outubro"))

    changed = update_entry(entry, {"description": ""})

    assert changed.description == entry_template.name


def test_a_change_the_ledger_refuses_saves_nothing_and_keeps_the_balance(
    make_entry: Any, current_account: CurrentAccount, other_condominium: Any, company: Any
) -> None:
    entry = post_entry(make_entry(kind=DEBIT, amount=Decimal("100.00")))
    foreign_center = CostCenter.objects.create(condominium=other_condominium, name="Normal")

    with pytest.raises(ValidationError):
        _ = update_entry(entry, {"amount": Decimal("500.00"), "cost_center": foreign_center})

    current_account.refresh_from_db()
    assert CurrentAccountEntry.objects.get(pk=entry.pk).amount == Decimal("100.00")
    assert current_account.balance == Decimal("-100.00")


def test_the_cached_balance_matches_the_ledger_after_any_sequence(
    make_entry: Any, current_account: CurrentAccount, staff_user: User
) -> None:
    first = post_entry(make_entry(kind=CREDIT, amount=Decimal("100.00")))
    second = post_entry(make_entry(kind=DEBIT, amount=Decimal("30.00")))
    second = update_entry(second, {"amount": Decimal("45.00")})
    _ = delete_entry(first)
    _ = reverse_entry(second, "Posted by mistake", datetime.date(2026, 10, 7), staff_user)

    current_account.refresh_from_db()
    assert current_account.balance == Decimal("0.00")
    assert current_account.balance == current_account.recalculated_balance()


def test_a_catalog_item_changes_the_sub_conta_and_creates_it_when_the_condominium_has_none(
    make_entry: Any, current_account: CurrentAccount, company: Any
) -> None:
    entry = post_entry(make_entry())
    item = CostCenterCatalogItem.objects.create(company=company, name="Fundo de obras")

    changed = update_entry(entry, {"catalog_item": item})

    sub_conta = CostCenter.objects.get(condominium=current_account.condominium, catalog_item=item)
    assert CurrentAccountEntry.objects.get(pk=changed.pk).cost_center == sub_conta


# ----- only a manual entry still standing changes (R10) -----


def test_an_automatic_entry_is_refused(make_account: Any, staff_user: User) -> None:
    entry = automatic_entry(make_account, staff_user)

    assert refusal(entry, "origin") == "current_account_entry.change.not_manual"


def test_a_reversal_is_refused(make_entry: Any, staff_user: User) -> None:
    original = post_entry(make_entry())
    reversal = reverse_entry(original, "Posted by mistake", datetime.date(2026, 10, 7), staff_user)

    assert refusal(reversal, "reversal_of") == "current_account_entry.change.is_a_reversal"


def test_a_reversed_entry_is_refused(make_entry: Any, staff_user: User) -> None:
    original = post_entry(make_entry())
    _ = reverse_entry(original, "Posted by mistake", datetime.date(2026, 10, 7), staff_user)

    assert refusal(original, NON_FIELD_ERRORS) == "current_account_entry.change.already_reversed"


def test_a_deleted_entry_is_refused(make_entry: Any) -> None:
    entry = post_entry(make_entry())
    _ = delete_entry(entry)

    assert refusal(entry, NON_FIELD_ERRORS) == "current_account_entry.change.already_deleted"


# ----- the API -----


def test_the_api_changes_a_manual_entry(api_client: APIClient, make_entry: Any, current_account: CurrentAccount) -> None:
    entry = post_entry(make_entry(kind=DEBIT, amount=Decimal("100.00")))

    response = api_client.patch(reverse(DETAIL, args=[entry.pk]), {"amount": "250.00", "description": "Taxa nova"}, format="json")

    assert response.status_code == status.HTTP_200_OK, response.data
    assert body(response)["amount"] == "250.00"
    assert body(response)["description"] == "Taxa nova"
    assert body(response)["registry"] == entry.registry
    current_account.refresh_from_db()
    assert current_account.balance == Decimal("-250.00")


def test_the_api_does_not_move_an_entry_to_another_condominium_batch_or_date(
    api_client: APIClient, make_entry: Any, other_condominium: Any, company: Any
) -> None:
    entry = post_entry(make_entry())
    other_account = CurrentAccount.objects.create(company=company, condominium=other_condominium)
    payload = {"current_account": str(other_account.pk), "entry_date": "2026-10-20", "amount": "7.00"}

    response = api_client.patch(reverse(DETAIL, args=[entry.pk]), payload, format="json")

    assert response.status_code == status.HTTP_200_OK, response.data
    stored = CurrentAccountEntry.objects.get(pk=entry.pk)
    assert stored.current_account_id == entry.current_account_id
    assert stored.entry_date == entry.entry_date
    assert stored.amount == Decimal("7.00")


def test_the_api_answers_a_coded_error_for_an_automatic_entry(api_client: APIClient, make_account: Any, staff_user: User) -> None:
    entry = automatic_entry(make_account, staff_user)

    response = api_client.patch(reverse(DETAIL, args=[entry.pk]), {"amount": "1.00"}, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "current_account_entry.change.not_manual" in {item["code"] for item in errors(response)}


def test_another_company_cannot_change_the_entry(other_api_client: APIClient, make_entry: Any) -> None:
    entry = post_entry(make_entry())

    response = other_api_client.patch(reverse(DETAIL, args=[entry.pk]), {"amount": "1.00"}, format="json")

    assert response.status_code == status.HTTP_404_NOT_FOUND


# ----- the audit log (R11) -----


def test_the_change_is_in_the_audit_log_with_the_actor(jwt_api_client: APIClient, make_entry: Any) -> None:
    entry = post_entry(make_entry(kind=DEBIT, amount=Decimal("100.00")))

    _ = jwt_api_client.patch(reverse(DETAIL, args=[entry.pk]), {"amount": "150.00"}, format="json")

    change = LogEntry.objects.get_for_object(entry).order_by("timestamp").last()
    assert change is not None
    assert change.changes["amount"] == ["100.00", "150.00"]
    assert change.actor is not None


def test_the_creation_is_not_in_the_audit_log_but_a_change_is(make_entry: Any) -> None:
    entry = post_entry(make_entry(kind=DEBIT, amount=Decimal("100.00")))
    assert not LogEntry.objects.get_for_object(entry).exists()

    _ = update_entry(entry, {"amount": Decimal("150.00")})

    assert [item.action for item in LogEntry.objects.get_for_object(entry)] == [LogEntry.Action.UPDATE]


def test_the_api_changes_the_sub_conta_by_its_catalog_item(
    api_client: APIClient, make_entry: Any, company: Any
) -> None:
    entry = post_entry(make_entry())
    item = CostCenterCatalogItem.objects.create(company=company, name="Fundo de obras")

    response = api_client.patch(reverse(DETAIL, args=[entry.pk]), {"catalog_item": str(item.pk)}, format="json")

    assert response.status_code == status.HTTP_200_OK, response.data
    assert str(body(response)["cost_center_catalog_item"]) == str(item.pk)
    assert body(response)["cost_center_name"] == "Fundo de obras"
