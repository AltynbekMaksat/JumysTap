from django.utils.translation import gettext_noop
from settings.language import render_message, user_language

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from .cache_utils import invalidate_vacancy_cache
from .models import Vacancy, VacancyNotificationLog


def send_once(key: str, email: str, subject: str, message: str) -> str:
    if not email:
        return "no_email"

    try:
        with transaction.atomic():
            VacancyNotificationLog.objects.create(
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
        VacancyNotificationLog.objects.filter(event_key=key).delete()
        raise

    return "sent"


@shared_task
def notify_owner_vacancy_published(vacancy_id: int) -> str:
    vacancy = (
        Vacancy.objects.select_related("company__owner", "category")
        .filter(pk=vacancy_id)
        .first()
    )
    if vacancy is None:
        return "not_found"

    if not vacancy.is_active:
        return "inactive"

    company = vacancy.company
    language = user_language(company.owner)
    return send_once(
        key=f"vacancy-published:{vacancy.pk}",
        email=company.owner.email,
        subject=render_message(gettext_noop("Your vacancy has been published"), language),
        message=render_message(gettext_noop("Company: {company}\nVacancy: {vacancy}\nCategory: {category}"), language, company=company.name, vacancy=vacancy.title, category=vacancy.category.name),
    )


@shared_task
def notify_owner_vacancy_status_changed(
    vacancy_id: int,
    expected_is_active: bool,
) -> str:
    vacancy = (
        Vacancy.objects.select_related("company__owner")
        .filter(pk=vacancy_id)
        .first()
    )
    if vacancy is None:
        return "not_found"

    if vacancy.is_active != expected_is_active:
        return "status_changed"

    status_label = "activated" if vacancy.is_active else "deactivated"
    company = vacancy.company
    language = user_language(company.owner)

    return send_once(
        key=f"vacancy-status:{vacancy.pk}:{status_label}:{int(vacancy.updated_at.timestamp())}",
        email=company.owner.email,
        subject=render_message(gettext_noop("Vacancy {status}"), language, status=render_message(status_label, language)),
        message=render_message(gettext_noop("Company: {company}\nVacancy: {vacancy}\nStatus: {status}"), language, company=company.name, vacancy=vacancy.title, status=render_message(status_label, language)),
    )


@shared_task
def deactivate_expired_vacancies() -> int:
    now = timezone.now()
    expired_qs = Vacancy.objects.select_related("company__owner").filter(
        is_active=True,
        expires_at__isnull=False,
        expires_at__lte=now,
    )
    expired_vacancies = list(expired_qs)
    if not expired_vacancies:
        return 0

    expired_ids = [v.pk for v in expired_vacancies]
    Vacancy.objects.filter(pk__in=expired_ids).update(is_active=False)

    for vacancy in expired_vacancies:
        invalidate_vacancy_cache(vacancy.pk)
        send_once(
            key=f"vacancy-expired:{vacancy.pk}",
            email=vacancy.company.owner.email,
            subject=render_message(gettext_noop("Your vacancy has expired"), user_language(vacancy.company.owner)),
            message=render_message(gettext_noop("Company: {company}\nVacancy '{vacancy}' has expired and was deactivated."), user_language(vacancy.company.owner), company=vacancy.company.name, vacancy=vacancy.title),
        )

    return len(expired_vacancies)