from typing import ClassVar

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class Company(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="companies",
        verbose_name=_("Owner"),
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"))
    location = models.CharField(_("Location"), max_length=255)
    industry = models.CharField(_("Industry"), max_length=100)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at"]
        verbose_name = _("Company")
        verbose_name_plural = _("Companies")

    def __str__(self) -> str:
        return self.name


class Review(models.Model):
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name=_("Company"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_reviews",
        verbose_name=_("User"),
    )
    rating = models.IntegerField(
        _("Rating"),
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
    )
    comment = models.TextField(_("Comment"))
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at"]
        verbose_name = _("Review")
        verbose_name_plural = _("Reviews")
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["company", "user"],
                name="unique_company_review_per_user",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.company.name} - {self.rating}/5"


class CompanyTranslation(models.Model):
    LANGUAGE_CHOICES = (
        ("en", _("English")),
        ("ru", _("Russian")),
        ("kk", _("Kazakh")),
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="translations",
        verbose_name=_("Company"),
    )
    language = models.CharField(
        _("Language"),
        max_length=2,
        choices=LANGUAGE_CHOICES,
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"))

    class Meta:
        verbose_name = _("Company translation")
        verbose_name_plural = _("Company translations")
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["company", "language"],
                name="unique_company_translation_language",
            )
        ]

    def __str__(self) -> str:
        return f"{self.company.name} ({self.language})"


class CompanyVerification(models.Model):
    STATUS_CHOICES: ClassVar[list] = [
        ("pending", _("Pending")),
        ("approved", _("Approved")),
        ("rejected", _("Rejected")),
    ]

    company = models.OneToOneField(
        Company,
        on_delete=models.CASCADE,
        related_name="verification",
        verbose_name=_("Company"),
    )
    status = models.CharField(
        _("Status"),
        max_length=10,
        choices=STATUS_CHOICES,
        default="pending",
    )
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        verbose_name = _("Company verification")
        verbose_name_plural = _("Company verifications")

    def __str__(self) -> str:
        return f"{self.company.name}: {self.get_status_display()}"


class CompanyNotificationLog(models.Model):
    event_key = models.CharField(_("Event key"), max_length=255, unique=True)
    recipient = models.EmailField(_("Recipient"))
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("Company notification log")
        verbose_name_plural = _("Company notification logs")

    def __str__(self) -> str:
        return self.event_key