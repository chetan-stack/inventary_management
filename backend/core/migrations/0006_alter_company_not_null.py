import django.db.models.deletion
from django.db import migrations, models

MODELS_LOWER = [
    'user', 'customer', 'supplier', 'material', 'part', 'workcenter', 'purchaseorder', 'auditlog',
]


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0005_backfill_default_company'),
    ]

    operations = [
        migrations.AlterField(
            model_name=model_name,
            name='company',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='core.company'),
        )
        for model_name in MODELS_LOWER
    ]
