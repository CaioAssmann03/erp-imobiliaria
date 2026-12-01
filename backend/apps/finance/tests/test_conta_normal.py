"""The Conta Normal, the administradora's standard sub-conta, is in every condominium (spec 073, R14)."""

import pytest

from apps.condominiums.models import Condominium
from apps.condominiums.services.create_condominium import create_condominium
from apps.core.models import Company

from ..models import CostCenter, CostCenterCatalogItem
from ..services.ensure_conta_normal import ensure_conta_normal

pytestmark = pytest.mark.django_db

CNPJ = "11222333000181"


def define_conta_normal(company: Company, **extra: object) -> CostCenterCatalogItem:
    return CostCenterCatalogItem.objects.create(company=company, name="Conta Normal", code=0, **extra)


def test_a_company_without_a_conta_normal_creates_nothing(condominium: Condominium) -> None:
    assert ensure_conta_normal(condominium) is None
    assert not CostCenter.objects.filter(condominium=condominium).exists()


def test_the_conta_normal_is_the_active_item_numbered_zero(condominium: Condominium, company: Company) -> None:
    item = define_conta_normal(company)

    created = ensure_conta_normal(condominium)

    assert created is not None
    assert (created.catalog_item, created.code, created.name) == (item, 0, "Conta Normal")
    again = ensure_conta_normal(condominium)
    assert again is not None and again.pk == created.pk


def test_an_inactive_conta_normal_is_not_given(condominium: Condominium, company: Company) -> None:
    _ = define_conta_normal(company, active=False)

    assert ensure_conta_normal(condominium) is None


def test_the_item_of_another_company_is_not_the_conta_normal(condominium: Condominium, other_company: Company) -> None:
    _ = define_conta_normal(other_company)

    assert ensure_conta_normal(condominium) is None


def test_a_new_condominium_gets_the_conta_normal_when_the_company_has_one(company: Company) -> None:
    item = define_conta_normal(company)

    condominium = create_condominium(company, {"name": "Residencial Sol", "cnpj": CNPJ})

    assert CostCenter.objects.filter(condominium=condominium, catalog_item=item).count() == 1


def test_a_new_condominium_gets_no_sub_conta_when_the_company_has_no_conta_normal(company: Company) -> None:
    condominium = create_condominium(company, {"name": "Residencial Sol", "cnpj": CNPJ})

    assert not CostCenter.objects.filter(condominium=condominium).exists()
