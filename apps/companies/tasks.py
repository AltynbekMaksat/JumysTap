from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import CompanyNotificationLog, CompanyVerification, Review


def send_once(key, email, subject, message):
    if not email:
        return "no_email"
    
    try:
        with transaction.atomic():
            CompanyNotificationLog.objects.create(
                event_key=key,
                recipient=email,
            )
    except IntegrityError:
        return "duplicate"
    
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
        )
    except Exception:
        CompanyNotificationLog.objects.filter(
            event_key=key,
        ).delete()
        raise

    return "sent"

@shared_task
def notify_owner_new_review(review_id):
    review = (
        Review.objects.select_related("company__owner")
        .filter(pk=review_id)
        .first()
    )

    if review is None:
        return "not_found"

    company = review.company

    return send_once(
        key=f"review:{review.pk}",
        email=company.owner.email,
        subject="New review for your company",
        message=(
            f"Company: {company.name}\n"
            f"Rating: {review.rating}/5\n"
            f"Comment: {review.comment}"
        ),
    )


@shared_task
def notify_owner_verification_result(
    verification_id,
    expected_status,
):
    verification = (
        CompanyVerification.objects
        .select_related("company__owner")
        .filter(pk=verification_id)
        .first()
    )

    if verification is None:
        return "not_found"

    if verification.status != expected_status:
        return "status_changed"

    if verification.status == "pending":
        return "pending"

    company = verification.company

    return send_once(
        key=(
            f"verification:{verification.pk}:"
            f"{verification.status}"
        ),
        email=company.owner.email,
        subject="Company verification result",
        message=(
            f"Company: {company.name}\n"
            f"Result: {verification.status}"
        ),
    )


@shared_task
def remind_admins_pending_verifications():
    pending_count = CompanyVerification.objects.filter(
        status="pending"
    ).count()

    if pending_count == 0:
        return 0

    User = get_user_model()

    admins = User.objects.filter(
        is_staff=True,
        is_active=True,
    ).exclude(email="")

    today = timezone.localdate()
    year, week, _ = today.isocalendar()

    sent_count = 0

    for admin in admins:
        result = send_once(
            key=(
                f"verification-reminder:"
                f"{year}:{week}:{admin.pk}"
            ),
            email=admin.email,
            subject="Pending company verifications",
            message=(
                f"{pending_count} company verification "
                "request(s) are pending."
            ),
        )

        if result == "sent":
            sent_count += 1

    return sent_count