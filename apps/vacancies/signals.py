from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache_utils import invalidate_category_cache, invalidate_vacancy_cache
from .models import JobCategory, JobCategoryTranslation, Vacancy, VacancyTranslation


@receiver(post_save, sender=Vacancy)
def invalidate_vacancy_on_save(sender, instance, **kwargs):
    vacancy_id = instance.pk
    transaction.on_commit(lambda: invalidate_vacancy_cache(vacancy_id))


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