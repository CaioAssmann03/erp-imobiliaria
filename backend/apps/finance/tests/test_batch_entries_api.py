"""The entries of a batch (spec 073, R3, R5, R7 and R13): the server sets the date, the competence and the description,
and the sub-conta can be named by its catalog item."""

from decimal import Decimal
from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.condominiums.models import Condominium
from apps.core.models import Company

from ..models import CostCenter, CostCenterCatalogItem, CurrentAccount, CurrentAccountEntry, EntryBatch, EntryTemplate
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


# ----- the sub-conta by its catalog item (R13) -----


def catalog_line(current_account: Any, entry_template: Any, catalog_item: Any, **extra: object) -> dict[str, object]:
    return {
        "current_account": str(current_account.pk),
        "entry_template": str(entry_template.pk),
        "catalog_item": str(catalog_item.pk),
        "kind": "debit",
        "amount": "40.00",
        **extra,
    }


def codes(response: Any) -> set[str | None]:
    return {item["code"] for item in errors(response)}


def test_a_manual_entry_creates_the_condominium_sub_conta_of_the_catalog_item(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    company: Company,
) -> None:
    item = CostCenterCatalogItem.objects.create(company=company, name="Fundo de obras")
    url = reverse(BATCH_ENTRIES, args=[entry_batch.pk])

    first = api_client.post(url, {"entries": [catalog_line(current_account, entry_template, item)]}, format="json")
    second = api_client.post(url, {"entries": [catalog_line(current_account, entry_template, item, amount="5.00")]}, format="json")

    assert (first.status_code, second.status_code) == (status.HTTP_201_CREATED, status.HTTP_201_CREATED), (first.data, second.data)
    sub_conta = CostCenter.objects.get(condominium=current_account.condominium, catalog_item=item)
    assert [str(first.data[0]["cost_center"]), str(second.data[0]["cost_center"])] == [str(sub_conta.pk)] * 2
    assert (first.data[0]["cost_center_name"], first.data[0]["cost_center_code"]) == (item.name, item.code)
    assert str(first.data[0]["cost_center_catalog_item"]) == str(item.pk)


def test_each_condominium_of_the_batch_gets_its_own_sub_conta(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    second_condominium_setup: tuple[CurrentAccount, CostCenter, EntryTemplate], company: Company,
) -> None:
    other_account, _, other_template = second_condominium_setup
    item = CostCenterCatalogItem.objects.create(company=company, name="Fundo de obras")
    payload = {
        "entries": [
            catalog_line(current_account, entry_template, item),
            catalog_line(other_account, other_template, item, kind="credit"),
        ]
    }

    response = api_client.post(reverse(BATCH_ENTRIES, args=[entry_batch.pk]), payload, format="json")

    assert response.status_code == status.HTTP_201_CREATED, response.data
    assert CostCenter.objects.filter(catalog_item=item).count() == 2
    assert response.data[0]["cost_center"] != response.data[1]["cost_center"]


def test_the_catalog_item_wins_when_a_line_also_names_a_sub_conta(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    cost_center: CostCenter, company: Company,
) -> None:
    item = CostCenterCatalogItem.objects.create(company=company, name="Fundo de obras")
    line_with_both = catalog_line(current_account, entry_template, item, cost_center=str(cost_center.pk))

    response = api_client.post(reverse(BATCH_ENTRIES, args=[entry_batch.pk]), {"entries": [line_with_both]}, format="json")

    assert response.status_code == status.HTTP_201_CREATED, response.data
    assert str(response.data[0]["cost_center_catalog_item"]) == str(item.pk)


def test_a_line_that_names_no_sub_conta_is_a_400(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
) -> None:
    payload = {"entries": [{"current_account": str(current_account.pk), "entry_template": str(entry_template.pk), "kind": "debit", "amount": "1.00"}]}

    response = api_client.post(reverse(BATCH_ENTRIES, args=[entry_batch.pk]), payload, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert any(item["field"] == "entries.0.catalog_item" and item["code"] == "required" for item in errors(response))


def test_the_catalog_item_of_another_company_is_not_found(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    other_company: Company,
) -> None:
    foreign = CostCenterCatalogItem.objects.create(company=other_company, name="Fundo de obras")

    response = api_client.post(
        reverse(BATCH_ENTRIES, args=[entry_batch.pk]), {"entries": [catalog_line(current_account, entry_template, foreign)]}, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert any(item["field"] == "entries.0.catalog_item" and item["code"] == "does_not_exist" for item in errors(response))


def test_an_inactive_catalog_item_is_a_coded_400_and_nothing_is_saved(
    api_client: APIClient, entry_batch: EntryBatch, current_account: CurrentAccount, entry_template: EntryTemplate,
    company: Company,
) -> None:
    item = CostCenterCatalogItem.objects.create(company=company, name="Fundo de obras", active=False)

    response = api_client.post(
        reverse(BATCH_ENTRIES, args=[entry_batch.pk]), {"entries": [catalog_line(current_account, entry_template, item)]}, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "cost_center.catalog_item.inactive" in codes(response)
    assert not CurrentAccountEntry.objects.exists()
    assert not CostCenter.objects.filter(catalog_item=item).exists()
