from datetime import datetime

from django.utils import timezone
from rest_framework import serializers
from apps.users.models import Role

from .models import Interview, InterviewFeedBack
from .services import SCHEDULABLE_STATUSES, interview_start_datetime


class InterviewFeedbackSerializer(serializers.ModelSerializer):
    """Used by the 'complete' action the interview comes from the URL."""
    class Meta:
        model=InterviewFeedBack
        fields=["id", "rating", "notes", "recommendation", "created_at", "updated_at"]
        read_only_fields=["id", "created_at", "updated_at"]


class InterviewFeedbackManageSerializer(InterviewFeedbackSerializer):
    """Used by the feedback CRUD endpoints: 'interview' is set only on create."""
    class Meta(InterviewFeedbackSerializer.Meta):
        fields = [
            "id", "interview", "rating", "notes", "recommendation",
            "created_at", "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance is not None:
            self.fields["interview"].read_only=True
            self.fields["interview"].required=False

    def validate_interview(self, interview):
        user = self.context["request"].user 
        if interview.application.vacancy.company.owner_id != user.id:
            raise serializers.ValidationError("You can only record results for your own interviews.")
        if interview.status != Interview.Status.COMPLETED:
            raise serializers.ValidationError("Feedback can only be added t complted interviews.")
        if InterviewFeedBack.objects.filter(interview=interview).exists():
            raise serializers.ValidationError("Feedback already exists for this interview.")
        return interview

class InterviewSerializer(serializers.ModelSerializer):
    feedback=InterviewFeedbackSerializer(read_only=True)

    class Meta:
        model=Interview
        fields=[
            "id", "application", "date", "start_time", "end_time",
            "type", "location", "meeting_link", "status", "confirmed_at",
            "feedback", "created_at", "updated_at",
        ]

        read_only_fields=[
            "id", "status", "confirmed_at", "feedback", "created_at", "updated_at"
        ]


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance is not None:
            self.fields["application"].read_only = True
            self.fields["application"].required = False

    def validate_application(self, application):
        user=self.context["request"].user
        
        if application.vacancy.company.owner_id!=user.id:
            raise serializers.ValidationError(
                "You can only schedule interviews for your own vacancies"
            )
        
        if not application.vacancy.is_active:
            raise serializers.ValidationError("This vacancy is no longer active")
        
        if application.status not in SCHEDULABLE_STATUSES:
            raise serializers.ValidationError(
                "Only shortlisted candidates can be invited to an interview"
            )
        return application

    def validate(self, attrs):
        instance=self.instance
        
        if instance:
            if instance.status!=Interview.Status.SCHEDULED:
                raise serializers.ValidationError(
                    "Only scheduled interviews can be changed!"
                )
            attrs.pop("application", None)

        def get(field):
            return attrs.get(field, getattr(instance, field, None))

        date, start, end=get("date"), get("start_time"), get("end_time")

        if end <= start:
            raise serializers.ValidationError(
                {"end_time": "End time must be after start time!"}
            )

        #The future-date rule applies only when the time is set or changed, so fixing a location before 10 minutes still works.

        if instance is None or "date" in attrs or "start_time" in attrs:
            if interview_start_datetime(date, start) <= timezone.now():
                raise serializers.ValidationError({"date": "Interview must be in the future."})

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
            raise serializers.ValidationError({"start_time": "This canditate already has an interview at that time."})

        itype = get("type")
        if itype==Interview.Type.ONLINE and not get("meeting_link"):
            raise serializers.ValidationError(
                {"meeting_link": "Meeting link is required for online interviews."}
            )
        
        if itype==Interview.Type.OFFLINE and not get("location"):
            raise serializers.ValidationError(
                {"location": "Location is required for offline interviews."}
            )
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        is_staff_side = user is not None and (user.is_staff or getattr(user, "role", None) == Role.EMPLOYER)
        if not is_staff_side:
            data.pop("feedback", None)
        return data

    
                