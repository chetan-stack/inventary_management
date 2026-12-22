from django.db import migrations

BACKFILL_MODELS = [
    'User', 'Customer', 'Supplier', 'Material', 'Part', 'WorkCenter', 'PurchaseOrder', 'AuditLog',
]


def backfill_company(apps, schema_editor):
    Company = apps.get_model('core', 'Company')
    default_company = None
    for model_name in BACKFILL_MODELS:
        model = apps.get_model('core', model_name)
        if model.objects.filter(company__isnull=True).exists():
            if default_company is None:
                default_company, _ = Company.objects.get_or_create(name='Default Company')
            model.objects.filter(company__isnull=True).update(company=default_company)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_company_auditlog_company_customer_company_and_more'),
    ]

    operations = [
        migrations.RunPython(backfill_company, noop_reverse),
    ]
