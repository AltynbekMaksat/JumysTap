import logging

from django.db import transaction
from django.utils import translation

from settings.language import user_language

from .language import status_label, t


def build_status_message(application, comment=""):
    user = application.user
    language = user_language(user)

    with translation.override(language):
        status = status_label(application.status)
        vacancy = application.vacancy.title
        subject = t("mail_status_subject", vacancy=vacancy, status=status)
        body = t(
            "mail_status_body",
            name=user.first_name or user.username,
            vacancy=vacancy,
            company=application.vacancy.company.name,
            status=status,
            comment=t("mail_comment", comment=comment) if comment else "",
        )
    return subject, body


def build_new_application_message(application):
    employer = application.vacancy.company.owner
    language = user_language(employer)
    applicant = application.user

    with translation.override(language):
        vacancy = application.vacancy.title
        subject = t("mail_new_subject", vacancy=vacancy)
        body = t(
            "mail_new_body",
            name=employer.first_name or employer.username,
            applicant=applicant.get_full_name() or applicant.username,
            vacancy=vacancy,
            resume=application.resume.title,
        )
    return subject, body


def build_reminder_message(employer, applications, hours):
    with translation.override(user_language(employer)):
        lines = "\n".join(
            f"- {app.vacancy.title}: "
            f"{app.user.get_full_name() or app.user.username} "
            f"({app.created_at:%d.%m.%Y})"
            for app in applications
        )
        subject = t("mail_reminder_subject", count=len(applications))
        body = t(
            "mail_reminder_body",
            name=employer.first_name or employer.username,
            hours=hours,
            lines=lines,
        )
    return subject, body


logger = logging.getLogger(__name__)


def _enqueue(task, *args):
    def send():
        try:
            task.delay(*args)
        except Exception:
            logger.exception("Could not enqueue %s %s", task.name, args)

    transaction.on_commit(send)


def enqueue_new_application(application):
    from .tasks import notify_employer_new_application

    _enqueue(notify_employer_new_application, str(application.pk))


def enqueue_status_change(history):
    from .tasks import notify_applicant_status_change

    _enqueue(notify_applicant_status_change, str(history.pk))
