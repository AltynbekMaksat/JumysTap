import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from .messages import translate_active


class Interview(models.Model):
    """Interview scheduled for one application."""

    class Type(models.TextChoices):
        ONLINE = "online", _("Online")
        OFFLINE = "offline", _("Offline")
        PHONE = "phone", _("Phone")

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    MAX_TYPE = 50
    MAX_LOCATION = 255
    MAX_STATUS = 50
    MAX_URL = 500

    """Interview and Application are connected so we get application_id"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.CASCADE,
        related_name="interviews",
        verbose_name=_("Application"),
    )

    date = models.DateField(_("Date"))
    start_time = models.TimeField(_("Start time"))
    end_time = models.TimeField(_("End time"))

    type = models.CharField(_("Type"), max_length=MAX_TYPE, choices=Type.choices)

    location = models.CharField(_("Location"), max_length=MAX_LOCATION, blank=True)

    meeting_link = models.URLField(_("Meeting link"), max_length=MAX_URL, blank=True)

    status = models.CharField(
        _("Status"),
        max_length=MAX_STATUS,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )

    confirmed_at = models.DateTimeField(_("Confirmed at"), null=True, blank=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)
    reminder_sent_at = models.DateTimeField(
        _("Reminder sent at"), null=True, blank=True
    )

    class Meta:
        ordering = ["date", "start_time"]
        verbose_name = _("Interview")
        verbose_name_plural = _("Interviews")
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="interview_end_after_start",
            ),
        ]

    def clean(self):
        """Used by the admin and by full_clean().

        The API repeats it in the serializer.
        """
        errors = {}
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            errors["end_time"] = translate_active("end_after_start")
        if self.type == self.Type.ONLINE and not self.meeting_link:
            errors["meeting_link"] = translate_active("link_required")
        if self.type == self.Type.OFFLINE and not self.location:
            errors["location"] = translate_active("location_required")
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{_('Interview')} {self.id} "
            f"({self.date} {self.start_time}, {self.get_status_display()})"
        )


class InterviewFeedBack(models.Model):
    class Recommendation(models.TextChoices):
        HIRE = "hire", _("Hire")
        MAYBE = "maybe", _("Maybe")
        NO_HIRE = "no_hire", _("Do not hire")

    MAX_REC = 20

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    interview = models.OneToOneField(
        Interview,
        on_delete=models.CASCADE,
        related_name="feedback",
        verbose_name=_("Interview"),
    )

    rating = models.PositiveSmallIntegerField(
        _("Rating"),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    notes = models.TextField(_("Notes"), blank=True)
    recommendation = models.CharField(
        _("Recommendation"), max_length=MAX_REC, choices=Recommendation.choices
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="interview_feedbacks",
        verbose_name=_("Created by"),
    )

    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        verbose_name = _("Interview feedback")
        verbose_name_plural = _("Interviews feedback")

    def __str__(self):
        return (
            f"{_('Interview feedback')} {self.interview_id}: "
            f"{self.rating}/5 ({self.get_recommendation_display()})"
        )


