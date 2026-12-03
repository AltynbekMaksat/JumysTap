from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .cache_utils import invalidate_category_cache, invalidate_vacancy_cache
from .models import JobCategory, JobCategoryTranslation, Vacancy, VacancyTranslation
from .tasks import (
    notify_owner_vacancy_published,
    notify_owner_vacancy_status_changed,
)


@receiver(pre_save, sender=Vacancy)
def save_previous_vacancy_state(sender, instance, **kwargs):
    if instance.pk:
        instance._previous_is_active = (
            Vacancy.objects.filter(pk=instance.pk)
            .values_list("is_active", flat=True)
            .first()
        )
    else:
        instance._previous_is_active = None


@receiver(post_save, sender=Vacancy)
def handle_vacancy_save(sender, instance, created, **kwargs):
    vacancy_id = instance.pk
    is_active = instance.is_active
    previous_is_active = getattr(instance, "_previous_is_active", None)

    def on_commit_actions() -> None:
        invalidate_vacancy_cache(vacancy_id)
        if created and is_active:
            notify_owner_vacancy_published.apply_async(
                args=[vacancy_id],
                countdown=10,
            )
        elif (
            not created
            and previous_is_active is not None
            and previous_is_active != is_active
        ):
            notify_owner_vacancy_status_changed.apply_async(
                args=[vacancy_id, is_active],
                countdown=10,
            )

    transaction.on_commit(on_commit_actions)


@receiver(post_delete, sender=Vacancy)
def invalidate_vacancy_on_delete(sender, instance, **kwargs):
    vacancy_id = instance.pk
    transaction.on_commit(lambda: invalidate_vacancy_cache(vacancy_id))


@receiver(post_save, sender=VacancyTranslation)
def invalidate_vacancy_translation_on_save(sender, instance, **kwargs):
    vacancy_id = instance.vacancy_id
    transaction.on_commit(lambda: invalidate_vacancy_cache(vacancy_id))


@receiver(post_delete, sender=VacancyTranslation)
def invalidate_vacancy_translation_on_delete(sender, instance, **kwargs):
    vacancy_id = instance.vacancy_id
    transaction.on_commit(lambda: invalidate_vacancy_cache(vacancy_id))


@receiver(post_save, sender=JobCategory)
def invalidate_category_on_save(sender, instance, **kwargs):
    transaction.on_commit(invalidate_category_cache)


@receiver(post_delete, sender=JobCategory)
def invalidate_category_on_delete(sender, instance, **kwargs):
    transaction.on_commit(invalidate_category_cache)


@receiver(post_save, sender=JobCategoryTranslation)
def invalidate_category_translation_on_save(sender, instance, **kwargs):
    transaction.on_commit(invalidate_category_cache)


@receiver(post_delete, sender=JobCategoryTranslation)
def invalidate_category_translation_on_delete(sender, instance, **kwargs):
    transaction.on_commit(invalidate_category_cache)