from typing import ClassVar

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Company(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="companies",
    )
    name = models.CharField(max_length=100)
    description = models.TextField()
    location = models.CharField(max_length=255)
    industry = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at"]
        verbose_name = "Company"
        verbose_name_plural = "Companies"

    def __str__(self) -> str:
        return self.name


class Review(models.Model):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="reviews"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_reviews",
    )

    rating = models.IntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
    )

    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at"]
        verbose_name = "Review"
        verbose_name_plural = "Reviews"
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
        ("en", "English"),
        ("ru", "Russian"),
        ("kk", "Kazakh"),
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="translations",
    )
    language = models.CharField(
        max_length=2,
        choices=LANGUAGE_CHOICES,
    )

    name = models.CharField(max_length=100)
    description = models.TextField()

    class Meta:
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
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    company = models.OneToOneField(
        Company,
        on_delete=models.CASCADE,
        related_name="verification",
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="pending",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.company.name}: {self.status}"
    

class CompanyNotificationLog(models.Model):
    event_key = models.CharField(
        max_length=255,
        unique=True,
    )

    recipient = models.EmailField()

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self) -> str:
        return self.event_key