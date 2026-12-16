from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class Role(models.TextChoices):
    JOB_SEEKER = "job_seeker", _("Job Seeker")
    EMPLOYER = "employer", _("Employer")


class Language(models.TextChoices):
    ENGLISH = "en", _("English")
    RUSSIAN = "ru", _("Russian")
    KAZAKH = "kk", _("Kazakh")


class User(AbstractUser):
    email = models.EmailField(_("email address"), unique=True)

    role = models.CharField(
        _("Role"),
        max_length=20,
        choices=Role.choices,
        default=Role.JOB_SEEKER,
    )

    preferred_language = models.CharField(
        _("Preferred language"),
        max_length=2,
        choices=Language.choices,
        default=Language.ENGLISH,
    )

    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    def __str__(self) -> str:
        return self.username


class JobSeekerProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="job_seeker_profile",
        verbose_name=_("User"),
    )

    phone = models.CharField(_("Phone"), max_length=20, blank=True)
    location = models.CharField(_("Location"), max_length=255, blank=True)
    bio = models.TextField(_("Bio"), blank=True)

    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        verbose_name = _("Job seeker profile")
        verbose_name_plural = _("Job seeker profiles")

    def __str__(self) -> str:
        return f"{self.user.username} {_('Profile')}"