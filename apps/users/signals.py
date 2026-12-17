from django.core.cache import cache
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User
from .tasks import send_welcome_email


@receiver(post_save, sender=User)
def user_created(sender, instance, created, **kwargs):
    if not created:
        return

    user_id = instance.pk

    transaction.on_commit(
        lambda: send_welcome_email.delay(user_id)
    )


@receiver(post_save, sender=User)
def invalidate_user_language_cache(sender, instance, **kwargs):
    cache.delete(f"user_language:{instance.pk}")