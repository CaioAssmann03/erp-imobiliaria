"""The summary of a batch (spec 073, R15), the next free number (R16) and the number of its batch on an entry (R17)."""

import datetime
from decimal import Decimal
from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.condominiums.models import Condominium
from apps.core.models import Company

from ..models import CostCenter, CurrentAccount, CurrentAccountEntry, EntryBatch, EntryTemplate
from ..services.delete_entry import delete_entry
from ..services.post_entry import post_entry
from .base import body, results

pytestmark = pytest.mark.django_db

LIST = "entry-batch-list"
DETAIL = "entry-batch-detail"
NEXT_NUMBER = "entry-batch-next-number"
ENTRIES = "current-account-entry-list"
CREDIT = CurrentAccountEntry.Kind.CREDIT
DEBIT = CurrentAccountEntry.Kind.DEBIT


def summary(row: dict[str, Any]) -> tuple[int, str, str, str]:
    return row["entries_count"], row["credit_total"], row["debit_total"], row["balance"]


# ----- the summary of a batch (R15) -----


def test_a_batch_without_entries_has_an_empty_summary(api_client: APIClient, entry_batch: EntryBatch) -> None:
    assert summary(results(api_client.get(reverse(LIST)))[0]) == (0, "0.00", "0.00", "0.00")


def test_the_summary_adds_up_the_entries_that_are_not_deleted(api_client: APIClient, entry_batch: EntryBatch, make_entry: Any) -> None:
    _ = post_entry(make_entry(kind=CREDIT, amount=Decimal("250.00")))
    _ = post_entry(make_entry(kind=CREDIT, amount=Decimal("100.50")))
    _ = post_entry(make_entry(kind=DEBIT, amount=Decimal("80.00")))
    gone = post_entry(make_entry(kind=DEBIT, amount=Decimal("1000.00")))
    _ = delete_entry(gone)

    assert summary(results(api_client.get(reverse(LIST)))[0]) == (3, "350.50", "80.00", "270.50")


def test_the_balance_of_a_batch_can_be_negative(api_client: APIClient, entry_batch: EntryBatch, make_entry: Any) -> None:
    _ = post_entry(make_entry(kind=DEBIT, amount=Decimal("100.00")))

    assert summary(results(api_client.get(reverse(LIST)))[0]) == (1, "0.00", "100.00", "-100.00")


def test_the_summary_covers_the_whole_batch_even_when_the_list_is_filtered_by_condominium(
    api_client: APIClient, company: Company, condominium: Condominium, other_condominium: Condominium, entry_batch: EntryBatch, make_entry: Any
) -> None:
    """The filter joins the entries too: summing over that join would count the entries of the condominium again and again."""
    other_account = CurrentAccount.objects.create(company=company, condominium=other_condominium)
    other_center = CostCenter.objects.create(condominium=other_condominium, name="Obras")
    other_template = EntryTemplate.objects.create(cost_center=other_center, name="PG Obras")
    _ = post_entry(make_entry(kind=CREDIT, amount=Decimal("10.00")))
    _ = post_entry(make_entry(kind=CREDIT, amount=Decimal("20.00")))
    _ = post_entry(
        make_entry(kind=DEBIT, amount=Decimal("5.00"), current_account=other_account, cost_center=other_center, entry_template=other_template)
    )

    for condominium_id in (condominium.pk, other_condominium.pk):
        rows = results(api_client.get(reverse(LIST), {"condominium": str(condominium_id)}))
        assert [summary(row) for row in rows] == [(3, "30.00", "5.00", "25.00")]


def test_a_new_batch_and_the_detail_carry_the_summary(api_client: APIClient, make_entry: Any) -> None:
    created = api_client.post(reverse(LIST), {"batch_date": "2026-11-03", "origin": "bank"}, format="json")
    assert created.status_code == status.HTTP_201_CREATED
    assert summary(body(created)) == (0, "0.00", "0.00", "0.00")

    batch = EntryBatch.objects.get(pk=body(created)["id"])
    _ = post_entry(make_entry(batch=batch, entry_date=batch.batch_date, kind=CREDIT, amount=Decimal("42.00")))

    assert summary(body(api_client.get(reverse(DETAIL, args=[batch.pk])))) == (1, "42.00", "0.00", "42.00")


# ----- the next free number (R16) -----


def test_the_next_number_is_one_in_a_month_without_batches(api_client: APIClient) -> None:
    response = api_client.get(reverse(NEXT_NUMBER), {"batch_date": "2026-12-04"})

    assert response.status_code == status.HTTP_200_OK
    assert body(response) == {"number": 1}


def test_the_next_number_follows_the_highest_one_of_the_month(api_client: APIClient, company: Company) -> None:
    for number in (1, 2, 5):
        _ = EntryBatch.objects.create(company=company, batch_date=datetime.date(2026, 12, number), origin="bank", number=number)
    _ = EntryBatch.objects.create(company=company, batch_date=datetime.date(2026, 11, 30), origin="bank", number=9)

    assert body(api_client.get(reverse(NEXT_NUMBER), {"batch_date": "2026-12-20"})) == {"number": 6}  # the highest is 5: the gap at 3 and 4 stays
    assert body(api_client.get(reverse(NEXT_NUMBER), {"batch_date": "2026-11-01"})) == {"number": 10}
    assert body(api_client.get(reverse(NEXT_NUMBER), {"batch_date": "2026-10-15"})) == {"number": 1}


def test_the_next_number_ignores_the_batches_of_another_company(api_client: APIClient, other_company: Company) -> None:
    _ = EntryBatch.objects.create(company=other_company, batch_date=datetime.date(2026, 12, 1), origin="bank", number=7)

    assert body(api_client.get(reverse(NEXT_NUMBER), {"batch_date": "2026-12-04"})) == {"number": 1}


def test_the_next_number_needs_a_valid_day(api_client: APIClient) -> None:
    assert api_client.get(reverse(NEXT_NUMBER)).status_code == status.HTTP_400_BAD_REQUEST
    assert api_client.get(reverse(NEXT_NUMBER), {"batch_date": "04/12/2026"}).status_code == status.HTTP_400_BAD_REQUEST


def test_the_next_number_is_the_one_a_batch_gets_when_its_number_is_left_out(api_client: APIClient, company: Company) -> None:
    _ = EntryBatch.objects.create(company=company, batch_date=datetime.date(2026, 12, 1), origin="bank", number=3)
    hint = body(api_client.get(reverse(NEXT_NUMBER), {"batch_date": "2026-12-09"}))["number"]

    created = api_client.post(reverse(LIST), {"batch_date": "2026-12-09", "origin": "bank"}, format="json")

    assert body(created)["number"] == hint == 4


# ----- the number of the batch on an entry (R17) -----


def test_an_entry_says_the_number_of_its_batch(api_client: APIClient, entry_batch: EntryBatch, make_entry: Any) -> None:
    _ = post_entry(make_entry())

    assert [row["batch_number"] for row in results(api_client.get(reverse(ENTRIES)))] == [entry_batch.number]
