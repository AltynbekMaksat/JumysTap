from django.utils import timezone
from rest_framework import serializers

from apps.users.models import Role

from .messages import translate
from .models import Interview, InterviewFeedBack
from .services import SCHEDULABLE_STATUSES, interview_start_datetime


class TranslatedErrorsMixin:
    def msg(self, key, **params):
        return translate(self.context.get("request"), key, **params)


class InterviewFeedbackSerializer(serializers.ModelSerializer):
    """Used by the 'complete' action the interview comes from the URL."""

    class Meta:
        model = InterviewFeedBack
        fields = ["id", "rating", "notes", "recommendation", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class InterviewFeedbackManageSerializer(
    TranslatedErrorsMixin, InterviewFeedbackSerializer
):
    """Used by the feedback CRUD endpoints: 'interview' is set only on create."""

    class Meta(InterviewFeedbackSerializer.Meta):
        fields = [
            "id", "interview", "rating", "notes", "recommendation",
            "created_at", "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance is not None:
            self.fields["interview"].read_only = True
            self.fields["interview"].required = False

    def validate_interview(self, interview):
        user = self.context["request"].user
        if interview.application.vacancy.company.owner_id != user.id:
            raise serializers.ValidationError(self.msg("feedback_own_only"))
        if interview.status != Interview.Status.COMPLETED:
            raise serializers.ValidationError(self.msg("feedback_completed_only"))
        if InterviewFeedBack.objects.filter(interview=interview).exists():
            raise serializers.ValidationError(self.msg("feedback_exists"))
        return interview


class InterviewSerializer(TranslatedErrorsMixin, serializers.ModelSerializer):
    feedback = InterviewFeedbackSerializer(read_only=True)
    status_display = serializers.SerializerMethodField()
    type_display = serializers.SerializerMethodField()

    class Meta:
        model = Interview
        fields = [
            "id", "application", "date", "start_time", "end_time",
            "type", "type_display", "location", "meeting_link",
            "status", "status_display", "confirmed_at",
            "feedback", "created_at", "updated_at",
        ]

        read_only_fields = [
            "id", "status", "confirmed_at", "feedback", "created_at", "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance is not None:
            self.fields["application"].read_only = True
            self.fields["application"].required = False

    def get_status_display(self, obj):
        return self.msg(f"status_{obj.status}")

    def get_type_display(self, obj):
        return self.msg(f"type_{obj.type}")

    def validate_application(self, application):
        user = self.context["request"].user

        if application.vacancy.company.owner_id != user.id:
            raise serializers.ValidationError(
                self.msg("schedule_own_only")
            )

        if not application.vacancy.is_active:
            raise serializers.ValidationError(self.msg("vacancy_inactive"))

        if application.status not in SCHEDULABLE_STATUSES:
            raise serializers.ValidationError(
                self.msg("not_shortlisted")
            )
        return application

    def validate(self, attrs):
        instance = self.instance

        if instance:
            if instance.status != Interview.Status.SCHEDULED:
                raise serializers.ValidationError(
                    self.msg("only_scheduled_editable")
                )
            attrs.pop("application", None)

        def get(field):
            return attrs.get(field, getattr(instance, field, None))

        date, start, end = get("date"), get("start_time"), get("end_time")

        if end <= start:
            raise serializers.ValidationError(
                {"end_time": self.msg("end_after_start")}
            )

        # The future-date rule applies only when the time is set or changed,
        # so fixing a location before 10 minutes still works.
        if instance is None or "date" in attrs or "start_time" in attrs:
            if interview_start_datetime(date, start) <= timezone.now():
                raise serializers.ValidationError({"date": self.msg("must_be_future")})

        application = instance.application if instance else attrs["application"]
        overlapping = Interview.objects.filter(
            application=application,
            status=Interview.Status.SCHEDULED,
            date=date,
            start_time__lt=end,
            end_time__gt=start,
        )
        if instance:
            overlapping = overlapping.exclude(pk=instance.pk)
        if overlapping.exists():
            raise serializers.ValidationError({"start_time": self.msg("overlap")})

        itype = get("type")
        if itype == Interview.Type.ONLINE and not get("meeting_link"):
            raise serializers.ValidationError(
                {"meeting_link": self.msg("link_required")}
            )

        if itype == Interview.Type.OFFLINE and not get("location"):
            raise serializers.ValidationError(
                {"location": self.msg("location_required")}
            )
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        is_staff_side = user is not None and (
            user.is_staff or getattr(user, "role", None) == Role.EMPLOYER
        )
        if not is_staff_side:
            data.pop("feedback", None)
        return data



class InterviewReadSerializer(InterviewSerializer):
    class Meta(InterviewSerializer.Meta):
        read_only_fields = InterviewSerializer.Meta.fields


class InterviewFeedbackManageReadSerializer(InterviewFeedbackManageSerializer):
    class Meta(InterviewFeedbackManageSerializer.Meta):
        read_only_fields = InterviewFeedbackManageSerializer.Meta.fields
