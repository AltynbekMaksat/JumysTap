from django.db import transaction
from base.cache import bump_version
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache_utils import invalidate_users
from .models import Application, ApplicationStatusHistory, Resume
from apps.companies.models import Company
from apps.vacancies.models import Vacancy
from apps.users.models import User


def _schedule_invalidation(application):
    user_ids = (application.user_id, application.vacancy.company.owner_id)
    transaction.on_commit(lambda: invalidate_users(*user_ids))


@receiver([post_save, post_delete], sender=Application)
def application_changed(sender, instance, **kwargs):
    _schedule_invalidation(instance)


@receiver([post_save, post_delete], sender=ApplicationStatusHistory)
def history_changed(sender, instance, **kwargs):
    _schedule_invalidation(instance.application)


@receiver([post_save, post_delete], sender=Company)
@receiver([post_save, post_delete], sender=Vacancy)
@receiver([post_save, post_delete], sender=Resume)
@receiver([post_save, post_delete], sender=User)
def related_application_changed(sender, instance, **kwargs):
    transaction.on_commit(lambda: bump_version("applications:related:version"))
    if sender in (Company, Vacancy, User):
        transaction.on_commit(lambda: bump_version("interviews:related:version"))
