import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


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
    # Language names stay written in their own language.
    EN = "en", "English"
    RU = "ru", "Русский"
    KK = "kk", "Қазақша"


class SkillLevel(models.TextChoices):
    BEGINNER = "beginner", _("Beginner")
    INTERMEDIATE = "intermediate", _("Intermediate")
    ADVANCED = "advanced", _("Advanced")
    EXPERT = "expert", _("Expert")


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
        verbose_name=_("User"),
    )
    title = models.CharField(
        _("Title"),
        max_length=TITLE_MAX_LENGTH,
    )
    summary = models.TextField(
        _("Summary"),
        blank=True,
    )
    is_default = models.BooleanField(
        _("Default"),
        default=False,
    )
    language = models.CharField(
        _("Language"),
        max_length=LANGUAGE_MAX_LENGTH,
        choices=ResumeLanguage.choices,
        default=ResumeLanguage.EN,
    )
    created_at = models.DateTimeField(
        _("Created at"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated at"),
        auto_now=True,
    )

    class Meta:
        ordering = ["-is_default", "-created_at"]
        verbose_name = _("Resume")
        verbose_name_plural = _("Resumes")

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
        verbose_name=_("Resume"),
    )
    language = models.CharField(
        _("Language"),
        max_length=LANGUAGE_MAX_LENGTH,
        choices=ResumeLanguage.choices,
    )
    title = models.CharField(
        _("Title"),
        max_length=TITLE_MAX_LENGTH,
    )
    summary = models.TextField(
        _("Summary"),
        blank=True,
    )

    class Meta:
        ordering = ["language"]
        verbose_name = _("Resume translation")
        verbose_name_plural = _("Resume translations")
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
        verbose_name=_("Resume"),
    )
    institution = models.CharField(
        _("Institution"),
        max_length=INSTITUTION_MAX_LENGTH,
    )
    degree = models.CharField(
        _("Degree"),
        max_length=DEGREE_MAX_LENGTH,
    )
    field_of_study = models.CharField(
        _("Field of study"),
        max_length=FIELD_OF_STUDY_MAX_LENGTH,
    )
    start_date = models.DateField(
        _("Start date"),
        null=False,
        blank=False,
    )
    end_date = models.DateField(
        _("End date"),
        null=True,
        blank=True,
    )
    description = models.TextField(
        _("Description"),
        blank=True,
    )

    class Meta:
        ordering = ["-start_date"]
        verbose_name = _("Education")
        verbose_name_plural = _("Educations")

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
        verbose_name=_("Resume"),
    )
    company_name = models.CharField(
        _("Company name"),
        max_length=COMPANY_NAME_MAX_LENGTH,
    )
    position = models.TextField(
        _("Position"),
        blank=True,
    )
    start_date = models.DateField(
        _("Start date"),
        null=True,
        blank=True,
    )
    end_date = models.DateField(
        _("End date"),
        null=True,
        blank=True,
    )
    description = models.TextField(
        _("Description"),
        blank=True,
    )

    class Meta:
        ordering = ["-start_date"]
        verbose_name = _("Experience")
        verbose_name_plural = _("Experiences")

    def __str__(self) -> str:
        return f"{self.position} at {self.company_name}"


class Skill(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(
        _("Name"),
        max_length=SKILL_NAME_MAX_LENGTH,
        unique=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = _("Skill")
        verbose_name_plural = _("Skills")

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
        verbose_name=_("Resume"),
    )
    skill = models.ForeignKey(
        to=Skill,
        on_delete=models.CASCADE,
        verbose_name=_("Skill"),
    )
    level = models.CharField(
        _("Level"),
        max_length=SKILL_LEVEL_MAX_LENGTH,
        choices=SkillLevel.choices,
        blank=True,
    )

    class Meta:
        verbose_name = _("Resume skill")
        verbose_name_plural = _("Resume skills")
        constraints = [
            models.UniqueConstraint(
                fields=["resume", "skill"],
                name="unique_resume_skill",
            )
        ]

    def __str__(self) -> str:
        return f"{self.resume.title}: {self.skill.name}"


class ApplicationStatus(models.TextChoices):
    APPLIED = "applied", _("Applied")
    VIEWED = "viewed", _("Viewed")
    INTERVIEW = "interview", _("Interview")
    ACCEPTED = "accepted", _("Accepted")
    REJECTED = "rejected", _("Rejected")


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
        verbose_name=_("User"),
    )
    vacancy = models.ForeignKey(
        to="vacancies.Vacancy",
        on_delete=models.CASCADE,
        verbose_name=_("Vacancy"),
    )
    resume = models.ForeignKey(
        to=Resume,
        on_delete=models.CASCADE,
        related_name="applications",
        verbose_name=_("Resume"),
    )
    status = models.CharField(
        _("Status"),
        max_length=STATUS_MAX_LENGTH,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.APPLIED,
    )
    cover_letter = models.TextField(
        _("Cover letter"),
        blank=True,
    )
    created_at = models.DateTimeField(
        _("Created at"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated at"),
        auto_now=True,
    )

    class Meta:
        verbose_name = _("Application")
        verbose_name_plural = _("Applications")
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
        verbose_name=_("Application"),
    )
    status = models.CharField(
        _("Status"),
        max_length=APP_HISTORY_STATUS_MAX_LENGTH,
        choices=ApplicationStatus.choices,
        null=True,
    )
    changed_at = models.DateTimeField(
        _("Changed at"),
        auto_now_add=True,
    )
    changed_by = models.ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name=_("Changed by"),
    )
    comment = models.TextField(
        _("Comment"),
        blank=True,
    )

    class Meta:
        ordering = ["changed_at"]
        verbose_name = _("Application status history entry")
        verbose_name_plural = _("Application status history")

    def __str__(self) -> str:
        return f"{self.application_id}: {self.status} by {self.changed_by}"


class ApplicationNotificationLog(models.Model):
    event_key = models.CharField(
        _("Event key"),
        max_length=EVENT_KEY_MAX_LENGTH,
        unique=True,
    )
    recipient = models.EmailField(
        _("Recipient"),
    )
    created_at = models.DateTimeField(
        _("Created at"),
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Application notification log")
        verbose_name_plural = _("Application notification logs")

    def __str__(self) -> str:
        return self.event_key
