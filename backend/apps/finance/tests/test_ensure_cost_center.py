"""The condominium's own sub-conta of a catalog item, created the first time it is used (spec 073, R13)."""

from typing import Any

import pytest
from django.core.exceptions import ValidationError

from apps.condominiums.models import Condominium
from apps.core.models import Company

from ..models import CostCenter, CostCenterCatalogItem
from ..services.ensure_cost_center import ensure_cost_center

pytestmark = pytest.mark.django_db


def catalog_item(company: Company, name: str = "Fundo de obras", **extra: Any) -> CostCenterCatalogItem:
    return CostCenterCatalogItem.objects.create(company=company, name=name, **extra)


def test_the_sub_conta_is_created_the_first_time_and_found_the_second(condominium: Condominium, company: Company) -> None:
    item = catalog_item(company)

    first = ensure_cost_center(condominium, item)
    second = ensure_cost_center(condominium, item)

    assert first.pk == second.pk
    assert (first.condominium, first.catalog_item, first.code, first.name) == (condominium, item, item.code, item.name)
    assert CostCenter.objects.filter(condominium=condominium, catalog_item=item).count() == 1


def test_each_condominium_has_its_own_sub_conta_of_the_same_item(
    condominium: Condominium, other_condominium: Condominium, company: Company
) -> None:
    item = catalog_item(company)

    assert ensure_cost_center(condominium, item).pk != ensure_cost_center(other_condominium, item).pk


def test_a_sub_conta_that_was_archived_is_not_brought_back(condominium: Condominium, company: Company) -> None:
    item = catalog_item(company)
    archived = ensure_cost_center(condominium, item)
    archived.delete()

    new = ensure_cost_center(condominium, item)

    assert new.pk != archived.pk
    assert new.deleted_at is None


def test_an_inactive_item_is_refused(condominium: Condominium, company: Company) -> None:
    item = catalog_item(company, active=False)

    with pytest.raises(ValidationError) as error:
        _ = ensure_cost_center(condominium, item)

    assert error.value.error_dict["catalog_item"][0].code == "cost_center.catalog_item.inactive"
    assert not CostCenter.objects.filter(condominium=condominium).exists()


def test_an_item_of_another_company_is_refused(condominium: Condominium, other_company: Company) -> None:
    foreign = catalog_item(other_company)

    with pytest.raises(ValidationError) as error:
        _ = ensure_cost_center(condominium, foreign)

    assert error.value.error_dict["catalog_item"][0].code == "cost_center.catalog_item.other_company"


def test_an_existing_inactive_sub_conta_is_returned_as_it_is(condominium: Condominium, company: Company) -> None:
    item = catalog_item(company)
    existing = ensure_cost_center(condominium, item)
    existing.active = False
    existing.save()

    assert ensure_cost_center(condominium, item).pk == existing.pk
