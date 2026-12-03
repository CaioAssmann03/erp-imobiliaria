from django.db import transaction

from apps.condominiums.models import Condominium
from apps.finance.models import CostCenter, CostCenterCatalogItem


@transaction.atomic
def ensure_cost_center(condominium: Condominium, catalog_item: CostCenterCatalogItem) -> CostCenter:
    """The condominium's own sub-conta of a catalog item: the one it has, or a new one created now (spec 073).

    Nothing has to be activated: a manual entry names the catalog item and the sub-conta appears the first time it
    is used. The caller holds the lock of the condominium's current account, which keeps two simultaneous postings
    from creating it twice; a new sub-conta goes through the model's rules like any other (the item is the company's
    and active).
    """
    existing = CostCenter.objects.filter(condominium=condominium, catalog_item=catalog_item).first()
    if existing is not None:
        return existing
    created = CostCenter(condominium=condominium, catalog_item=catalog_item)
    created.full_clean()
    created.save()
    return created
