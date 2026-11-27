"""Accounts app signals."""
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User


@receiver(post_save, sender=User)
def log_user_creation(sender, instance, created, **kwargs):
    """Audit-log every new user creation."""
    if created:
        from apps.audit.models import audit_log
        audit_log(
            actor=None,
            action='user_created',
            target=instance,
            metadata={'role': instance.role, 'phone': instance.phone},
        )
