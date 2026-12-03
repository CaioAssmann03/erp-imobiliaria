from django.db import transaction

from apps.condominiums.models import Condominium
from apps.finance.models import CostCenter, CostCenterCatalogItem
from apps.finance.services.ensure_cost_center import ensure_cost_center


@transaction.atomic
def ensure_conta_normal(condominium: Condominium) -> CostCenter | None:
    """The condominium's *Conta Normal*, the administradora's standard sub-conta (spec 073).

    None while the company has not defined one: the catalog item numbered 0 is the company's to create, never ours.
    """
    conta_normal = CostCenterCatalogItem.conta_normal_of(condominium.company_id)
    return None if conta_normal is None else ensure_cost_center(condominium, conta_normal)
