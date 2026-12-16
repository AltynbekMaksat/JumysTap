from typing import ClassVar

from django.db import models
from django.utils.translation import gettext_lazy as _


class JobCategory(models.Model):
    name = models.CharField(_("Name"), max_length=100, unique=True)
    description = models.TextField(_("Description"), blank=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["name"]
        verbose_name = _("Job Category")
        verbose_name_plural = _("Job Categories")

    def __str__(self) -> str:
        return self.name


class Vacancy(models.Model):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", _("Full-time")
        PART_TIME = "part_time", _("Part-time")
        CONTRACT = "contract", _("Contract")
        REMOTE = "remote", _("Remote")
        INTERNSHIP = "internship", _("Internship")
        FREELANCE = "freelance", _("Freelance")

    class WorkType(models.TextChoices):
        ONSITE = "onsite", _("On-site")
        REMOTE = "remote", _("Remote")
        HYBRID = "hybrid", _("Hybrid")

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="vacancies",
        verbose_name=_("Company"),
    )
    category = models.ForeignKey(
        JobCategory,
        on_delete=models.PROTECT,
        related_name="vacancies",
        verbose_name=_("Category"),
    )
    title = models.CharField(_("Title"), max_length=255)
    description = models.TextField(_("Description"))
    requirements = models.TextField(_("Requirements"), blank=True)
    employment_type = models.CharField(
        _("Employment type"),
        max_length=50,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    work_type = models.CharField(
        _("Work type"),
        max_length=20,
        choices=WorkType.choices,
        default=WorkType.ONSITE,
    )
    location = models.CharField(_("Location"), max_length=255, blank=True)
    salary_min = models.DecimalField(
        _("Minimum salary"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    salary_max = models.DecimalField(
        _("Maximum salary"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(_("Is active"), default=True)
    expires_at = models.DateTimeField(_("Expires at"), null=True, blank=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at"]
        verbose_name = _("Vacancy")
        verbose_name_plural = _("Vacancies")

    def __str__(self) -> str:
        return self.title


class JobCategoryTranslation(models.Model):
    LANGUAGE_CHOICES = (
        ("en", _("English")),
        ("ru", _("Russian")),
        ("kk", _("Kazakh")),
    )

    category = models.ForeignKey(
        JobCategory,
        on_delete=models.CASCADE,
        related_name="translations",
        verbose_name=_("Category"),
    )
    language = models.CharField(
        _("Language"), max_length=2, choices=LANGUAGE_CHOICES
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True)

    class Meta:
        verbose_name = _("Job category translation")
        verbose_name_plural = _("Job category translations")
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["category", "language"],
                name="unique_job_category_translation_language",
            )
        ]

    def __str__(self) -> str:
        return f"{self.category.name} ({self.language})"


class VacancyTranslation(models.Model):
    LANGUAGE_CHOICES = (
        ("en", _("English")),
        ("ru", _("Russian")),
        ("kk", _("Kazakh")),
    )

    vacancy = models.ForeignKey(
        Vacancy,
        on_delete=models.CASCADE,
        related_name="translations",
        verbose_name=_("Vacancy"),
    )
    language = models.CharField(
        _("Language"), max_length=2, choices=LANGUAGE_CHOICES
    )
    title = models.CharField(_("Title"), max_length=255)
    description = models.TextField(_("Description"))
    requirements = models.TextField(_("Requirements"), blank=True)

    class Meta:
        verbose_name = _("Vacancy translation")
        verbose_name_plural = _("Vacancy translations")
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["vacancy", "language"],
                name="unique_vacancy_translation_language",
            )
        ]

    def __str__(self) -> str:
        return f"{self.vacancy.title} ({self.language})"


class VacancyNotificationLog(models.Model):
    event_key = models.CharField(_("Event key"), max_length=255, unique=True)
    recipient = models.EmailField(_("Recipient"))
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("Vacancy notification log")
        verbose_name_plural = _("Vacancy notification logs")

    def __str__(self) -> str:
        return self.event_key