from django.contrib.auth.models import AbstractUser
from django.db import models


# Create your models here.
class Language(models.TextChoices):
    EN = "en", "English"
    RU = "ru", "Русский"
    KK = "kk", "Қазақша"


class Role(models.TextChoices):
    JOB_SEEKER = "job_seeker", "Job Seeker"
    EMPLOYER = "employer", "Employer"


class User(AbstractUser):
    email = models.EmailField(unique=True)

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.JOB_SEEKER,
    )
    prefered_language = models.CharField(
        max_length=10,
        choices=Language.choices,
        default=Language.EN,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.username

class JobSeekerProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="job_seeker_profile",
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
    )

    location = models.CharField(
        max_length=255,
        blank=True,
    )

    bio = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.user.username} Profile"