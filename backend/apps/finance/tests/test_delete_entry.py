"""Deleting a manual entry (spec 073, R9, R10 and R11): it is marked as deleted, leaves the balance and the statement, and its row stays."""

import datetime
from decimal import Decimal
from typing import Any

import pytest
from auditlog.models import LogEntry
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User

from ..models import CurrentAccount, CurrentAccountEntry, EntryBatch
from ..services.delete_entry import delete_entry
from ..services.post_entry import post_entry
from ..services.reverse_entry import reverse_entry
from ..services.settle_account_payable import AccountPayablePayment, settle_account_payable
from .base import body, errors, results

pytestmark = pytest.mark.django_db

DETAIL = "current-account-entry-detail"
LIST = "current-account-entry-list"
BALANCES = "current-account-balances"
CREDIT = CurrentAccountEntry.Kind.CREDIT


def error_codes_of(response: Any) -> set[str | None]:
    return {item["code"] for item in errors(response)}


# ----- what leaves and what stays (R9) -----


def test_a_deleted_entry_leaves_the_balance_and_the_statement(
    make_entry: Any, current_account: CurrentAccount, api_client: APIClient
) -> None:
    kept = post_entry(make_entry(kind=CREDIT, amount=Decimal("30.00")))
    entry = post_entry(make_entry(kind=CREDIT, amount=Decimal("100.00")))

    _ = delete_entry(entry)

    current_account.refresh_from_db()
    assert current_account.balance == Decimal("30.00")
    assert current_account.balance == current_account.recalculated_balance()
    assert not CurrentAccountEntry.objects.filter(pk=entry.pk).exists()
    assert [row["id"] for row in results(api_client.get(reverse(LIST)))] == [str(kept.pk)]
    balances = api_client.get(reverse(BALANCES, args=[current_account.pk]))
    assert Decimal(str(body(balances)["balance"])) == Decimal("30.00")


def test_the_row_stays_with_its_registry_number_and_the_registry_is_not_reused(make_entry: Any) -> None:
    entry = post_entry(make_entry())
    registry = entry.registry

    _ = delete_entry(entry)
    later = post_entry(make_entry())

    stored = CurrentAccountEntry.all_objects.get(pk=entry.pk)
    assert stored.deleted_at is not None
    assert stored.is_archived
    assert stored.registry == registry
    assert later.registry > registry


def test_a_batch_or_an_account_that_only_has_deleted_entries_still_cannot_be_deleted(
    make_entry: Any, entry_batch: EntryBatch, current_account: CurrentAccount
) -> None:
    _ = delete_entry(post_entry(make_entry()))

    with pytest.raises(ValidationError) as batch_error:
        entry_batch.delete()
    with pytest.raises(ValidationError) as account_error:
        current_account.delete()

    assert batch_error.value.code == "entry_batch.deletion.has_entries"
    assert account_error.value.code == "current_account.deletion.has_entries"


# ----- the API -----


def test_the_api_deletes_a_manual_entry(api_client: APIClient, make_entry: Any, current_account: CurrentAccount) -> None:
    entry = post_entry(make_entry(kind=CREDIT, amount=Decimal("100.00")))
    detail = reverse(DETAIL, args=[entry.pk])

    response = api_client.delete(detail)

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert api_client.get(detail).status_code == status.HTTP_404_NOT_FOUND
    assert api_client.delete(detail).status_code == status.HTTP_404_NOT_FOUND
    current_account.refresh_from_db()
    assert current_account.balance == Decimal("0.00")


def test_another_company_cannot_delete_the_entry(other_api_client: APIClient, make_entry: Any) -> None:
    entry = post_entry(make_entry())

    assert other_api_client.delete(reverse(DETAIL, args=[entry.pk])).status_code == status.HTTP_404_NOT_FOUND
    assert CurrentAccountEntry.objects.filter(pk=entry.pk).exists()


# ----- only a manual entry still standing is deleted (R10) -----


def test_an_automatic_entry_is_not_deleted(api_client: APIClient, make_account: Any, staff_user: User) -> None:
    _ = settle_account_payable(
        make_account(), AccountPayablePayment(datetime.date(2026, 10, 18), Decimal("1250.00"), "pix", staff_user)
    )
    entry = CurrentAccountEntry.objects.get(origin=CurrentAccountEntry.Origin.AUTOMATIC_PAYABLE)

    response = api_client.delete(reverse(DETAIL, args=[entry.pk]))

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "current_account_entry.change.not_manual" in error_codes_of(response)
    assert CurrentAccountEntry.objects.filter(pk=entry.pk).exists()


def test_a_reversed_entry_and_its_reversal_are_not_deleted(api_client: APIClient, make_entry: Any, staff_user: User) -> None:
    original = post_entry(make_entry())
    reversal = reverse_entry(original, "Posted by mistake", datetime.date(2026, 10, 7), staff_user)

    reversed_response = api_client.delete(reverse(DETAIL, args=[original.pk]))
    reversal_response = api_client.delete(reverse(DETAIL, args=[reversal.pk]))

    assert reversed_response.status_code == status.HTTP_400_BAD_REQUEST
    assert "current_account_entry.change.already_reversed" in error_codes_of(reversed_response)
    assert reversal_response.status_code == status.HTTP_400_BAD_REQUEST
    assert "current_account_entry.change.is_a_reversal" in error_codes_of(reversal_response)


# ----- the audit log (R11) -----


def test_the_deletion_is_in_the_audit_log_with_the_actor(jwt_api_client: APIClient, make_entry: Any) -> None:
    entry = post_entry(make_entry())

    _ = jwt_api_client.delete(reverse(DETAIL, args=[entry.pk]))

    deletion = LogEntry.objects.get_for_object(entry).order_by("timestamp").last()
    assert deletion is not None
    assert "deleted_at" in deletion.changes
    assert deletion.actor is not None
