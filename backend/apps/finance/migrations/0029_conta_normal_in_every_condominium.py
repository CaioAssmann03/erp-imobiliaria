from django.db import migrations

CONTA_NORMAL_CODE = 0  # the number of the administradora's standard sub-conta in the catalog


def give_every_condominium_its_conta_normal(apps, schema_editor):  # type: ignore[no-untyped-def]
    """Each company that defined its Conta Normal (an active catalog item numbered 0) gives it to every condominium
    that does not have it yet. A company without that item, an archived condominium and a condominium that already has
    it are left as they are; running it again changes nothing."""
    item_model = apps.get_model("finance", "CostCenterCatalogItem")
    cost_center_model = apps.get_model("finance", "CostCenter")
    condominium_model = apps.get_model("condominiums", "Condominium")
    for item in item_model.objects.filter(code=CONTA_NORMAL_CODE, active=True):
        condominiums_with_it = cost_center_model.objects.filter(catalog_item=item, deleted_at__isnull=True).values(
            "condominium_id"
        )
        missing = condominium_model.objects.filter(company_id=item.company_id, deleted_at__isnull=True).exclude(
            pk__in=condominiums_with_it
        )
        cost_center_model.objects.bulk_create(
            [
                cost_center_model(condominium=condominium, catalog_item=item, code=item.code, name=item.name, active=True)
                for condominium in missing
            ]
        )


class Migration(migrations.Migration):
    """Spec 073: the Conta Normal is in every condominium (it is created with a new one by `ensure_conta_normal`)."""

    dependencies = [
        ("condominiums", "0019_case_insensitive_unique_text"),
        ("finance", "0028_entry_soft_delete"),
    ]

    operations = [
        migrations.RunPython(give_every_condominium_its_conta_normal, migrations.RunPython.noop),
    ]
