from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import (
    Application,
    ApplicationNotificationLog,
    ApplicationStatus,
    ApplicationStatusHistory,
)
from .notifications import (
    build_new_application_message,
    build_reminder_message,
    build_status_message,
)

REMINDER_HOURS = getattr(settings, "APPLICATION_REVIEW_REMINDER_HOURS", 24)


def send_once(key, email, subject, message):
    if not email:
        return "no_email"

    try:
        with transaction.atomic():
            ApplicationNotificationLog.objects.create(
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
        ApplicationNotificationLog.objects.filter(event_key=key).delete()
        raise

    return "sent"


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def notify_applicant_status_change(history_id):
    history = (
        ApplicationStatusHistory.objects.select_related(
            "application__user",
            "application__vacancy__company",
        )
        .filter(pk=history_id)
        .first()
    )
    if history is None:
        return "not_found"

    application = history.application
    subject, body = build_status_message(application, history.comment)
    return send_once(
        key=f"application-status:{history.pk}",
        email=application.user.email,
        subject=subject,
        message=body,
    )


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def notify_employer_new_application(application_id):
    application = (
        Application.objects.select_related(
            "user", "resume", "vacancy__company__owner"
        )
        .filter(pk=application_id)
        .first()
    )
    if application is None:
        return "not_found"

    subject, body = build_new_application_message(application)
    return send_once(
        key=f"application-new:{application.pk}",
        email=application.vacancy.company.owner.email,
        subject=subject,
        message=body,
    )


@shared_task
def remind_employers_pending_applications():
    border = timezone.now() - timedelta(hours=REMINDER_HOURS)
    pending = (
        Application.objects.filter(
            status=ApplicationStatus.APPLIED,
            created_at__lte=border,
        )
        .select_related("user", "vacancy__company__owner")
        .order_by("created_at")
    )

    by_employer = {}
    for application in pending:
        employer = application.vacancy.company.owner
        by_employer.setdefault(employer, []).append(application)

    today = timezone.localdate().isoformat()
    sent = 0
    for employer, applications in by_employer.items():
        subject, body = build_reminder_message(
            employer, applications, REMINDER_HOURS
        )
        result = send_once(
            key=f"application-reminder:{today}:{employer.pk}",
            email=employer.email,
            subject=subject,
            message=body,
        )
        if result == "sent":
            sent += 1
    return sent
