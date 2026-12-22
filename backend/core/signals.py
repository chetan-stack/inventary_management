from django.db.models.signals import post_save, post_delete
from django.forms.models import model_to_dict

from .middleware import get_current_user
from .models import AuditLog, Customer, Supplier, Material, Part, PurchaseOrder, WorkCenter

AUDITED_MODELS = [Customer, Supplier, Material, Part, WorkCenter, PurchaseOrder]


def _log_save(sender, instance, created, **kwargs):
    # ponytail: dumps full state, not a field diff; add diffing if audit
    # trail needs to show what changed.
    AuditLog.objects.create(
        company=instance.company,
        model_name=sender.__name__,
        object_id=str(instance.pk),
        action='created' if created else 'updated',
        changes=model_to_dict(instance),
        user=get_current_user(),
    )


def _log_delete(sender, instance, **kwargs):
    AuditLog.objects.create(
        company=instance.company,
        model_name=sender.__name__,
        object_id=str(instance.pk),
        action='deleted',
        changes=model_to_dict(instance),
        user=get_current_user(),
    )


def register():
    for model in AUDITED_MODELS:
        post_save.connect(_log_save, sender=model, dispatch_uid=f'audit_save_{model.__name__}')
        post_delete.connect(_log_delete, sender=model, dispatch_uid=f'audit_delete_{model.__name__}')
