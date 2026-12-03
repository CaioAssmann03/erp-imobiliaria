import apps.finance.validators
import django.db.models.functions.datetime
from django.db import migrations, models


class Migration(migrations.Migration):
    """Spec 073, step 3 of 3: every batch has its number, once per company and month."""

    dependencies = [("finance", "0026_number_existing_entry_batches")]

    operations = [
        migrations.AlterField(
            model_name="entrybatch",
            name="number",
            field=models.PositiveIntegerField(
                blank=True,
                validators=[apps.finance.validators.validate_positive_batch_number],
            ),
        ),
        migrations.AddConstraint(
            model_name="entrybatch",
            constraint=models.UniqueConstraint(
                models.F("company"),
                django.db.models.functions.datetime.ExtractYear("batch_date"),
                django.db.models.functions.datetime.ExtractMonth("batch_date"),
                models.F("number"),
                name="entry_batch_unique_number_per_month",
                violation_error_code="entry_batch.number.duplicate_in_month",
                violation_error_message="A batch with this number already exists in this month.",
            ),
        ),
    ]
