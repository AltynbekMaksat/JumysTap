from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache_utils import invalidate_users
from .models import Application, ApplicationStatusHistory


def _schedule_invalidation(application):
    user_ids = (application.user_id, application.vacancy.company.owner_id)
    transaction.on_commit(lambda: invalidate_users(*user_ids))


@receiver([post_save, post_delete], sender=Application)
def application_changed(sender, instance, **kwargs):
    _schedule_invalidation(instance)


@receiver([post_save, post_delete], sender=ApplicationStatusHistory)
def history_changed(sender, instance, **kwargs):
    _schedule_invalidation(instance.application)
