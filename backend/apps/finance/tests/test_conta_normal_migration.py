"""The Conta Normal given to the condominiums that already exist (spec 073, R14).

Each test goes back to the schema before the data migration, creates the world with the historical models, migrates
forward and checks what each condominium has. The schema is brought back to the latest migration afterwards.
"""

from collections.abc import Iterator
from typing import Any

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.state import StateApps
from django.utils import timezone

from apps.core.testing import SEEDED_COMPANY_CNPJ

pytestmark = pytest.mark.django_db(transaction=True)

BEFORE = [("finance", "0028_entry_soft_delete")]


def migrate(targets: list[tuple[str, str]]) -> StateApps:
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


def latest() -> list[tuple[str, str]]:
    return list(MigrationExecutor(connection).loader.graph.leaf_nodes())


@pytest.fixture(autouse=True)
def restore_the_latest_schema() -> Iterator[None]:
    yield
    migrate(latest())


def companies(apps: StateApps) -> tuple[Any, Any]:
    company_model: Any = apps.get_model("core", "Company")
    first, _ = company_model.objects.get_or_create(
        cnpj=SEEDED_COMPANY_CNPJ, defaults={"legal_name": "ADMINISTRADORA EXEMPLO LTDA"}
    )
    second = company_model.objects.create(cnpj="45723174000110", legal_name="OUTRA ADMINISTRADORA LTDA")
    return first, second


def make_condominium(apps: StateApps, company: Any, number: int, **extra: Any) -> Any:
    condominium_model: Any = apps.get_model("condominiums", "Condominium")
    return condominium_model.objects.create(company=company, name=f"Residencial {number}", cnpj=f"1122233300018{number}", **extra)


def conta_normal_of(apps: StateApps, condominium: Any) -> list[Any]:
    cost_center_model: Any = apps.get_model("finance", "CostCenter")
    return list(cost_center_model.objects.filter(condominium_id=condominium.pk, code=0))


def test_every_live_condominium_of_a_company_with_a_conta_normal_gets_it() -> None:
    apps = migrate(BEFORE)
    company, other_company = companies(apps)
    item_model: Any = apps.get_model("finance", "CostCenterCatalogItem")
    cost_center_model: Any = apps.get_model("finance", "CostCenter")
    item = item_model.objects.create(company=company, code=0, name="Conta Normal")
    plain, archived, already_has_it, elsewhere = (
        make_condominium(apps, company, 1),
        make_condominium(apps, company, 2, deleted_at=timezone.now()),
        make_condominium(apps, company, 3),
        make_condominium(apps, other_company, 4),
    )
    kept = cost_center_model.objects.create(condominium=already_has_it, catalog_item=item, code=0, name="Conta Normal")

    new_apps = migrate(latest())

    given = conta_normal_of(new_apps, plain)
    assert [(center.catalog_item_id, center.name, center.active) for center in given] == [(item.pk, "Conta Normal", True)]
    assert conta_normal_of(new_apps, archived) == []
    assert [center.pk for center in conta_normal_of(new_apps, already_has_it)] == [kept.pk]
    assert conta_normal_of(new_apps, elsewhere) == []


def test_a_company_without_an_active_conta_normal_is_left_alone() -> None:
    apps = migrate(BEFORE)
    company, other_company = companies(apps)
    item_model: Any = apps.get_model("finance", "CostCenterCatalogItem")
    _ = item_model.objects.create(company=company, code=0, name="Conta Normal", active=False)
    inactive_owner, no_item_owner = make_condominium(apps, company, 1), make_condominium(apps, other_company, 2)

    new_apps = migrate(latest())

    assert conta_normal_of(new_apps, inactive_owner) == []
    assert conta_normal_of(new_apps, no_item_owner) == []


def test_going_back_keeps_the_sub_contas_it_gave() -> None:
    apps = migrate(BEFORE)
    company, _ = companies(apps)
    item_model: Any = apps.get_model("finance", "CostCenterCatalogItem")
    _ = item_model.objects.create(company=company, code=0, name="Conta Normal")
    condominium = make_condominium(apps, company, 1)
    new_apps = migrate(latest())
    assert len(conta_normal_of(new_apps, condominium)) == 1

    old_apps = migrate(BEFORE)

    assert len(conta_normal_of(old_apps, condominium)) == 1
