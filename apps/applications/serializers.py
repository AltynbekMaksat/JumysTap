from django.db import IntegrityError, transaction
from rest_framework import serializers

from apps.users.models import Role
from .notifications import enqueue_new_application
from .services import change_application_status
from .language import status_label, t

from .models import (
    STATUS_TRANSITIONS,
    Application,
    ApplicationStatus,
    ApplicationStatusHistory,
)


class ApplicationStatusHistorySerializer(serializers.ModelSerializer):
    changed_by = serializers.CharField(
        source="changed_by.username", read_only=True
    )

    class Meta:
        model = ApplicationStatusHistory
        fields = [
            "id",
            "application",
            "status",
            "changed_at",
            "changed_by",
            "comment"
        ]
        read_only_fields = fields


class ApplicationReadSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.username", read_only=True)
    vacancy_title = serializers.CharField(
        source="vacancy.title",
        read_only=True
    )
    resume_title = serializers.CharField(source="resume.title", read_only=True)
    status_display = serializers.SerializerMethodField()
    status_history = ApplicationStatusHistorySerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Application
        fields = [
            "id",
            "user",
            "vacancy",
            "vacancy_title",
            "resume",
            "resume_title",
            "cover_letter",
            "status",
            "status_display",
            "status_history",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_status_display(self, obj):
        return status_label(obj.status)


class ApplicationCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Application
        fields = [
            "vacancy",
            "resume",
            "cover_letter"
        ]
        validators = []

    def validate(self, attrs):
        user = self.context["request"].user
        vacancy = attrs["vacancy"]
        resume = attrs["resume"]

        if user.role != Role.JOB_SEEKER:
            raise serializers.ValidationError(
                t("apply_seekers_only")
            )

        if not vacancy.is_active:
            raise serializers.ValidationError(
                {"vacancy": t("vacancy_inactive")}
            )

        if resume.user_id != user.pk:
            raise serializers.ValidationError(
                {"resume": t("own_resume_only")}
            )

        if Application.objects.filter(user=user, vacancy=vacancy).exists():
            raise serializers.ValidationError(
                {"vacancy": t("already_applied")}
            )
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user

        try:
            with transaction.atomic():
                application = Application.objects.create(
                    user=user,
                    status=ApplicationStatus.APPLIED,
                    **validated_data,
                )
                ApplicationStatusHistory.objects.create(
                    application=application,
                    status=ApplicationStatus.APPLIED,
                    changed_by=user,
                    comment="Application submitted",
                )
        except IntegrityError:
            raise serializers.ValidationError(
                {"vacancy": t("already_applied")}
            )
        enqueue_new_application(application)
        return application


class ApplicationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ["cover_letter"]


class ApplicationStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ApplicationStatus.choices)
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate_status(self, value):
        current = self.instance.status
        if value == current:
            raise serializers.ValidationError(
                t("status_same", status=status_label(value))
            )
        if value not in STATUS_TRANSITIONS[current]:
            allowed = ", ".join(
                status_label(item) for item in sorted(STATUS_TRANSITIONS[current])
            ) or t("status_none")
            raise serializers.ValidationError(
                t(
                    "status_transition",
                    current=status_label(current),
                    new=status_label(value),
                    allowed=allowed,
                )
            )
        return value

    def update(self, instance, validated_data):
        return change_application_status(
            instance,
            validated_data["status"],
            changed_by=self.context["request"].user,
            comment=validated_data.get("comment", ""),
        )
