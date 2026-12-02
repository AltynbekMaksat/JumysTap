from django.conf import settings
from django.core.mail import send_mail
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
            name=employer.first_name or employer.username,
            applicant=applicant.get_full_name() or applicant.username,
            vacancy=vacancy,
            resume=application.resume.title,
        )
    return subject, body


def _send(email, subject, body):
    if not email:
        return 0
    return send_mail(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [email],
        fail_silently=True,
    )


def notify_status_change(application, comment=""):
    subject, body = build_status_message(application, comment)
    return _send(application.user.email, subject, body)


def notify_new_application(application):
    subject, body = build_new_application_message(application)
    return _send(application.vacancy.company.owner.email, subject, body)