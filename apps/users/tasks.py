
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import translation
from django.utils.translation import gettext as _

from base.i18n import user_language

from .models import JobSeekerProfile, User


def send_user_email(user, subject, message):
    if not user.email:
        return "no_email"

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )

    return "sent"


@shared_task
def send_welcome_email(user_id):
    user = User.objects.filter(pk=user_id).first()

    if user is None:
        return "not_found"

    with translation.override(user_language(user)):
        subject = _("Welcome to JumysTap!")
        message = _(
            "Hello, %(name)s!\n\nWelcome to JumysTap!\n"
            "We are glad to have you with us."
        ) % {"name": user.first_name or user.username}

    return send_user_email(user=user, subject=subject, message=message)


@shared_task
def send_profile_completion_reminder(user_id):
    user = User.objects.filter(pk=user_id).first()

    if user is None:
        return "not_found"

    profile = (
        JobSeekerProfile.objects
        .filter(user=user)
        .first()
    )

    if profile is None:
        return "profile_not_found"

    with translation.override(user_language(user)):
        missing_fields = []

        if not profile.phone:
            missing_fields.append(_("phone number"))

        if not profile.location:
            missing_fields.append(_("location"))

        if not profile.bio:
            missing_fields.append(_("bio"))

        if not missing_fields:
            return "profile_complete"

        subject = _("Complete your JumysTap profile")
        message = _(
            "Hello, %(name)s!\n\n"
            "Your job seeker profile is not complete yet.\n"
            "Please add: %(fields)s.\n"
            "A complete profile helps employers learn more about you."
        ) % {
            "name": user.first_name or user.username,
            "fields": ", ".join(missing_fields),
        }

    return send_user_email(user=user, subject=subject, message=message)


@shared_task
def remind_incomplete_profiles():
    profiles = (
        JobSeekerProfile.objects
        .select_related("user")
        .filter(user__is_active=True)
        .exclude(user__email="")
        .filter(
            Q(phone="")
            | Q(location="")
            | Q(bio="")
        )
    )

    sent_count = 0

    for profile in profiles:
        result = send_profile_completion_reminder.run(
            profile.user_id
        )

        if result == "sent":
            sent_count += 1

    return sent_count

