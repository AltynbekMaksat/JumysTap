from typing import ClassVar

from django.db import models


class JobCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["name"]
        verbose_name = "Job Category"
        verbose_name_plural = "Job Categories"

    def __str__(self) -> str:
        return self.name


class Vacancy(models.Model):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        CONTRACT = "contract", "Contract"
        REMOTE = "remote", "Remote"
        INTERNSHIP = "internship", "Internship"
        FREELANCE = "freelance", "Freelance"

    class WorkType(models.TextChoices):
        ONSITE = "onsite", "On-site"
        REMOTE = "remote", "Remote"
        HYBRID = "hybrid", "Hybrid"

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="vacancies",
    )
    category = models.ForeignKey(
        JobCategory,
        on_delete=models.PROTECT,
        related_name="vacancies",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    employment_type = models.CharField(
        max_length=50,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    work_type = models.CharField(
        max_length=20,
        choices=WorkType.choices,
        default=WorkType.ONSITE,
    )
    location = models.CharField(max_length=255, blank=True)
    salary_min = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    salary_max = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at"]
        verbose_name = "Vacancy"
        verbose_name_plural = "Vacancies"

    def __str__(self) -> str:
        return self.title


class JobCategoryTranslation(models.Model):
    LANGUAGE_CHOICES = (
        ("en", "English"),
        ("ru", "Russian"),
        ("kk", "Kazakh"),
    )

    category = models.ForeignKey(
        JobCategory,
        on_delete=models.CASCADE,
        related_name="translations",
    )
    language = models.CharField(
        max_length=2,
        choices=LANGUAGE_CHOICES,
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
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
        ("en", "English"),
        ("ru", "Russian"),
        ("kk", "Kazakh"),
    )

    vacancy = models.ForeignKey(
        Vacancy,
        on_delete=models.CASCADE,
        related_name="translations",
    )
    language = models.CharField(
        max_length=2,
        choices=LANGUAGE_CHOICES,
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    requirements = models.TextField(blank=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["vacancy", "language"],
                name="unique_vacancy_translation_language",
            )
        ]

    def __str__(self) -> str:
        return f"{self.vacancy.title} ({self.language})"


class VacancyNotificationLog(models.Model):
    event_key = models.CharField(max_length=255, unique=True,)

    recipient = models.EmailField()
    created_at= models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.event_key