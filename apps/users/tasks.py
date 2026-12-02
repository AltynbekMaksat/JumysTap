
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q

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

    return send_user_email(
        user=user,
        subject="Welcome to JumysTap!",
        message=(
            f"Hello, {user.first_name or user.username}!\n\n"
            "Welcome to JumysTap!\n"
            "We are glad to have you with us."
        ),
    )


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

    missing_fields = []

    if not profile.phone:
        missing_fields.append("phone number")

    if not profile.location:
        missing_fields.append("location")

    if not profile.bio:
        missing_fields.append("bio")

    if not missing_fields:
        return "profile_complete"

    fields = ", ".join(missing_fields)

    return send_user_email(
        user=user,
        subject="Complete your JumysTap profile",
        message=(
            f"Hello, {user.first_name or user.username}!\n\n"
            "Your job seeker profile is not complete yet.\n"
            f"Please add: {fields}.\n"
            "A complete profile helps employers learn more about you."
        ),
    )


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
