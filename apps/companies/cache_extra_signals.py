from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.vacancies.cache_utils import invalidate_category_cache

from .cache_utils import (
    invalidate_company_cache,
    invalidate_company_list_cache,
)
from .models import Company, CompanyTranslation, Review


def clear_company_and_list(company_id):
    invalidate_company_cache(company_id)
    invalidate_company_list_cache()
    invalidate_category_cache()


@receiver([post_save, post_delete], sender=Company)
def invalidate_company_on_change(sender, instance, **kwargs):
    company_id = instance.pk

    transaction.on_commit(lambda: clear_company_and_list(company_id))


@receiver([post_save, post_delete], sender=Review)
def invalidate_review_on_change(sender, instance, **kwargs):
    company_id = instance.company_id

    transaction.on_commit(lambda: clear_company_and_list(company_id))


@receiver([post_save, post_delete], sender=CompanyTranslation)
def invalidate_translation_on_change(sender, instance, **kwargs):
    company_id = instance.company_id

    transaction.on_commit(lambda: clear_company_and_list(company_id))
