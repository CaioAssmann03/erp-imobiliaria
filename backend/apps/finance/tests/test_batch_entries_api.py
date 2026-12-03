"""The entries of a batch (spec 073, R3, R5 and R7): the server sets the date, the competence and the description."""

from decimal import Decimal
from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.condominiums.models import Condominium
from apps.core.models import Company

from ..models import CostCenter, CurrentAccount, CurrentAccountEntry, EntryBatch, EntryTemplate
from .base import body, errors

pytestmark = pytest.mark.django_db

BATCH_ENTRIES = "entry-batch-post-entries"
ENTRIES = "current-account-entry-list"


def line(current_account: Any, entry_template: Any, cost_center: Any, **extra: object) -> dict[str, object]:
    return {
        "current_account": str(current_account.pk),
        "entry_template": str(entry_template.pk),
        "cost_center": str(cost_center.pk),
        "kind": "debit",
        "amount": "40.00",
        **extra,
    }


@pytest.fixture
def second_condominium_setup(company: Company, other_condominium: Condominium) -> tuple[CurrentAccount, CostCenter, EntryTemplate]:
    account = CurrentAccount.objects.create(company=company, condominium=other_condominium)
    center = CostCenter.objects.create(condominium=other_condominium, name="Normal")
    template = EntryTemplate.objects.create(cost_center=center, name="TARIFA")
    return account, center, template


def test_the_server_sets_the_date_the_competence_and_the_description(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    cost_center: CostCenter,
) -> None:
    payload = {"entries": [line(current_account, entry_template, cost_center)]}

    response = api_client.post(reverse(BATCH_ENTRIES, args=[entry_batch.pk]), payload, format="json")

    assert response.status_code == status.HTTP_201_CREATED, response.data
    entry = response.data[0]
    assert entry["entry_date"] == "2026-10-06"
    assert entry["competence_month"] == "2026-10-01"
    assert entry["description"] == entry_template.name


def test_a_description_typed_on_the_line_is_kept(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    cost_center: CostCenter,
) -> None:
    payload = {"entries": [line(current_account, entry_template, cost_center, description="Tarifa de outubro")]}

    response = api_client.post(reverse(BATCH_ENTRIES, args=[entry_batch.pk]), payload, format="json")

    assert response.status_code == status.HTTP_201_CREATED, response.data
    assert response.data[0]["description"] == "Tarifa de outubro"


def test_a_date_sent_on_the_line_is_ignored(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    cost_center: CostCenter,
) -> None:
    payload = {"entries": [line(current_account, entry_template, cost_center, entry_date="2026-11-20", competence_month="2026-11-01")]}

    response = api_client.post(reverse(BATCH_ENTRIES, args=[entry_batch.pk]), payload, format="json")

    assert response.status_code == status.HTTP_201_CREATED, response.data
    assert (response.data[0]["entry_date"], response.data[0]["competence_month"]) == ("2026-10-06", "2026-10-01")


def test_a_batch_takes_more_entries_later_from_other_condominiums(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    cost_center: CostCenter, second_condominium_setup: tuple[CurrentAccount, CostCenter, EntryTemplate],
) -> None:
    other_account, other_center, other_template = second_condominium_setup
    url = reverse(BATCH_ENTRIES, args=[entry_batch.pk])

    first = api_client.post(url, {"entries": [line(current_account, entry_template, cost_center)]}, format="json")
    second = api_client.post(url, {"entries": [line(other_account, other_template, other_center, kind="credit")]}, format="json")
    third = api_client.post(url, {"entries": [line(current_account, entry_template, cost_center, amount="5.00")]}, format="json")

    assert [first.status_code, second.status_code, third.status_code] == [status.HTTP_201_CREATED] * 3
    assert CurrentAccountEntry.objects.filter(batch=entry_batch).count() == 3
    current_account.refresh_from_db()
    other_account.refresh_from_db()
    assert current_account.balance == Decimal("-45.00")
    assert other_account.balance == Decimal("40.00")


# ----- the entry endpoint takes the same defaults -----


def test_the_entry_endpoint_takes_the_date_of_the_batch_when_it_is_left_out(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    cost_center: CostCenter,
) -> None:
    payload = {**line(current_account, entry_template, cost_center), "batch": str(entry_batch.pk)}

    response = api_client.post(reverse(ENTRIES), payload, format="json")

    assert response.status_code == status.HTTP_201_CREATED, response.data
    data = body(response)
    assert (data["entry_date"], data["competence_month"], data["description"]) == ("2026-10-06", "2026-10-01", entry_template.name)


def test_a_date_other_than_the_one_of_the_batch_is_a_coded_400(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    cost_center: CostCenter,
) -> None:
    payload = {
        **line(current_account, entry_template, cost_center),
        "batch": str(entry_batch.pk),
        "entry_date": "2026-10-07",
        "competence_month": "2026-10-01",
    }

    response = api_client.post(reverse(ENTRIES), payload, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "current_account_entry.entry_date.not_the_batch_date" in {item["code"] for item in errors(response)}
    assert not CurrentAccountEntry.objects.exists()
