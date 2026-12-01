from django.db import migrations, models


class Migration(migrations.Migration):
    """Spec 073: a deleted manual entry keeps its row (`deleted_at`), and a blank description is allowed
    (it becomes the name of the entry template when the entry is saved)."""

    dependencies = [
        ("finance", "0027_entry_batch_number_required"),
    ]

    operations = [
        migrations.AddField(
            model_name="currentaccountentry",
            name="deleted_at",
            field=models.DateTimeField(blank=True, db_index=True, editable=False, null=True),
        ),
        migrations.AlterField(
            model_name="currentaccountentry",
            name="description",
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
