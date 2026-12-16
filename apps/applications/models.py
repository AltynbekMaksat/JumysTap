import uuid
from django.db import models
from django.conf import settings


# Create your models here.
TITLE_MAX_LENGTH = 255
INSTITUTION_MAX_LENGTH = 255
DEGREE_MAX_LENGTH = 255
FIELD_OF_STUDY_MAX_LENGTH = 255
COMPANY_NAME_MAX_LENGTH = 255
SKILL_NAME_MAX_LENGTH = 255
STATUS_MAX_LENGTH = 50
APP_HISTORY_STATUS_MAX_LENGTH = 50
POSITION_MAX_LENGTH = 255
SKILL_LEVEL_MAX_LENGTH = 255
LANGUAGE_MAX_LENGTH = 10
EVENT_KEY_MAX_LENGTH = 255


class ResumeLanguage(models.TextChoices):
    EN = "en", "English"
    RU = "ru", "Русский"
    KK = "kk", "Қазақша"


class SkillLevel(models.TextChoices):
    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced"
    EXPERT = "expert", "Expert"


class Resume(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resumes",
    )
    title = models.CharField(
        max_length=TITLE_MAX_LENGTH,
    )
    summary = models.TextField(
        blank=True,
    )
    is_default = models.BooleanField(
        default=False,
    )
    language = models.CharField(
        max_length=LANGUAGE_MAX_LENGTH,
        choices=ResumeLanguage.choices,
        default=ResumeLanguage.EN,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-is_default", "-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.user})"


class ResumeTranslation(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    resume = models.ForeignKey(
        to=Resume,
        on_delete=models.CASCADE,
        related_name="translations",
    )
    language = models.CharField(
        max_length=LANGUAGE_MAX_LENGTH,
        choices=ResumeLanguage.choices,
    )
    title = models.CharField(
        max_length=TITLE_MAX_LENGTH,
    )
    summary = models.TextField(
        blank=True,
    )

    class Meta:
        ordering = ["language"]
        constraints = [
            models.UniqueConstraint(
                fields=["resume", "language"],
                name="unique_resume_translation_language",
            )
        ]

    def __str__(self) -> str:
        return f"{self.resume.title} [{self.language}]"


class Education(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    resume = models.ForeignKey(
        to=Resume,
        on_delete=models.CASCADE,
        related_name="educations",
    )
    institution = models.CharField(
        max_length=INSTITUTION_MAX_LENGTH,
    )
    degree = models.CharField(
        max_length=DEGREE_MAX_LENGTH,
    )
    field_of_study = models.CharField(
        max_length=FIELD_OF_STUDY_MAX_LENGTH,
    )
    start_date = models.DateField(
        null=False,
        blank=False,
    )
    end_date = models.DateField(
        null=True,
        blank=True,
    )
    description = models.TextField(
        blank=True,
    )

    class Meta:
        ordering = ["-start_date"]

    def __str__(self) -> str:
        return f"{self.degree}, {self.institution}"


class Experience(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    resume = models.ForeignKey(
        to=Resume,
        on_delete=models.CASCADE,
        related_name="experiences",
    )
    company_name = models.CharField(
        max_length=COMPANY_NAME_MAX_LENGTH,
    )
    position = models.TextField(
        blank=True,
    )
    start_date = models.DateField(
        null=True,
        blank=True,
    )
    end_date = models.DateField(
        null=True,
        blank=True,
    )
    description = models.TextField(
        blank=True,
    )

    class Meta:
        ordering = ["-start_date"]

    def __str__(self) -> str:
        return f"{self.position} at {self.company_name}"


class Skill(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(
        max_length=SKILL_NAME_MAX_LENGTH,
        unique=True,
    )

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ResumeSkill(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    resume = models.ForeignKey(
        to=Resume,
        on_delete=models.CASCADE,
        related_name="resume_skills",
    )
    skill = models.ForeignKey(
        to=Skill,
        on_delete=models.CASCADE,
    )
    level = models.CharField(
        max_length=SKILL_LEVEL_MAX_LENGTH,
        choices=SkillLevel.choices,
        blank=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['resume', 'skill'],
                name="unique_resume_skill",
            )
        ]

    def __str__(self) -> str:
        return f"{self.resume.title}: {self.skill.name}"


class ApplicationStatus (models.TextChoices):
    APPLIED = "applied", "Applied"
    VIEWED = "viewed", "Viewed"
    INTERVIEW = "interview", "Interview"
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Rejected"


STATUS_TRANSITIONS = {
    ApplicationStatus.APPLIED: {
        ApplicationStatus.VIEWED,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.VIEWED: {
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.INTERVIEW: {
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.ACCEPTED: set(),
    ApplicationStatus.REJECTED: set(),
}
FINAL_STATUSES = {ApplicationStatus.ACCEPTED, ApplicationStatus.REJECTED}


class Application(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    vacancy = models.ForeignKey(
        to="vacancies.Vacancy",
        on_delete=models.CASCADE,
    )
    resume = models.ForeignKey(
        to=Resume,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    status = models.CharField(
        max_length=STATUS_MAX_LENGTH,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.APPLIED,
    )
    cover_letter = models.TextField(
        blank=True,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "vacancy"],
                name="unique_user_vacancy_application",
            )
        ]

    def __str__(self) -> str:
        return f"{self.user} -> {self.vacancy} ({self.status})"

    @property
    def is_final(self) -> bool:
        return self.status in FINAL_STATUSES


class ApplicationStatusHistory(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    application = models.ForeignKey(
        to=Application,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    status = models.CharField(
        max_length=APP_HISTORY_STATUS_MAX_LENGTH,
        choices=ApplicationStatus.choices,
        null=True,
    )
    changed_at = models.DateTimeField(
        auto_now_add=True,
    )
    changed_by = models.ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )
    comment = models.TextField(
        blank=True,
    )

    class Meta:
        ordering = ["changed_at"]
        verbose_name_plural = "Application status history"

    def __str__(self) -> str:
        return f"{self.application_id}: {self.status} by {self.changed_by}"


class ApplicationNotificationLog(models.Model):
    event_key = models.CharField(
        max_length=EVENT_KEY_MAX_LENGTH,
        unique=True,
    )
    recipient = models.EmailField()
    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.event_key
