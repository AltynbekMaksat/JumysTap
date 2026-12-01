from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import CompanyVerification, Review
from .tasks import (
    notify_owner_new_review,
    notify_owner_verification_result,
)


@receiver(post_save, sender=Review)
def new_review_created(sender, instance, created, **kwargs):
    if not created:
        return

    review_id = instance.pk

    transaction.on_commit(
        lambda: notify_owner_new_review.apply_async(
            args=[review_id],
            countdown=30,
        )
    )


@receiver(pre_save, sender=CompanyVerification)
def save_previous_status(sender, instance, **kwargs):
    if instance.pk:
        instance._previous_status = (
            CompanyVerification.objects
            .filter(pk=instance.pk)
            .values_list("status", flat=True)
            .first()
        )
    else:
        instance._previous_status = None


@receiver(post_save, sender=CompanyVerification)
def verification_status_changed(
    sender,
    instance,
    created,
    **kwargs,
):
    if created:
        return

    if instance.status == "pending":
        return

    if instance.status == getattr(
        instance,
        "_previous_status",
        None,
    ):
        return

    verification_id = instance.pk
    status = instance.status

    transaction.on_commit(
        lambda: notify_owner_verification_result.apply_async(
            args=[verification_id, status],
            countdown=10,
        )
    )