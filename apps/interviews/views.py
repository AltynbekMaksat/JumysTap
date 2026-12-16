from types import SimpleNamespace

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.applications.models import Application
from apps.users.models import Role
from base.pagination import CustomPageNumberPagination
from settings.rate_limit import rate_limit
from settings.language import UserLanguageMixin

from .cache_utils import DETAIL_TTL, LIST_TTL, InterviewCacheMixin
from .messages import translate
from .models import Interview, InterviewFeedBack
from .serializers import (
    InterviewSerializer,
    InterviewReadSerializer,
    InterviewFeedbackSerializer,
    InterviewFeedbackManageSerializer,
    InterviewFeedbackManageReadSerializer,
)
from .permissions import (
    IsEmployer,
    IsInterviewEmployer,
    IsInterviewJobSeeker,
    IsInterviewParticipant,
    is_interview_employer,
)
from .services import (
    SCHEDULABLE_STATUSES,
    interview_start_datetime,
    mark_applications_interview,
)
from .tasks import (
    notify_interview_cancelled,
    notify_interview_rescheduled,
    notify_interview_scheduled,
    queue_after_commit,
)


class InterviewQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Interview.Status.choices, required=False)
    type = serializers.ChoiceField(choices=Interview.Type.choices, required=False)
    date = serializers.DateField(required=False)
    application = serializers.UUIDField(required=False)


class InterviewViewSet(UserLanguageMixin, InterviewCacheMixin, viewsets.ModelViewSet):
    serializer_class = InterviewSerializer

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return InterviewReadSerializer
        return InterviewSerializer
    pagination_class = CustomPageNumberPagination
    http_method_names = [
        "get", "post", "put", "patch", "delete", "head", "options"
    ]

    def get_queryset(self):
        user = self.request.user
        qs = Interview.objects.select_related(
            "application__vacancy__company",
            "feedback",
        )

        if not user.is_staff:
            if user.role == Role.EMPLOYER:
                qs = qs.filter(application__vacancy__company__owner=user)
            else:
                qs = qs.filter(application__user=user)
        if self.action == "list":
            filters = InterviewQuerySerializer(data=self.request.query_params.dict())
            filters.is_valid(raise_exception=True)
            qs = qs.filter(**filters.validated_data)
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            classes = [IsInterviewParticipant]
        elif self.action == "confirm":
            classes = [IsInterviewJobSeeker]
        elif self.action == "cancel":
            classes = [IsInterviewParticipant]
        else:
            classes = [
                IsEmployer
                if self.action == "create"
                else IsInterviewEmployer
            ]

        return [c() for c in classes]

    # Rate limit wraps the cache, so cache hits are counted too.

    @rate_limit(limit=200, period=3600, scope="interview-list")
    def list(self, request, *args, **kwargs):
        key = self.interview_cache_key("list")
        return self.cache_response(
            key,
            LIST_TTL,
            lambda: super(InterviewViewSet, self).list(
                request, *args, **kwargs
            ),
        )

    @rate_limit(limit=300, period=3600, scope="interview-detail")
    def retrieve(self, request, *args, **kwargs):
        self.get_object()
        key = self.interview_cache_key("detail", kwargs.get("pk"))
        return self.cache_response(
            key,
            DETAIL_TTL,
            lambda: super(InterviewViewSet, self).retrieve(
                request, *args, **kwargs
            ),
        )

    # Writes (invalidate by signal).

    @rate_limit(limit=30, period=3600, scope="interview-create")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="interview-update")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="interview-delete")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @transaction.atomic
    def perform_create(self, serializer):
        application = serializer.validated_data["application"]
        application = Application.objects.select_for_update().get(pk=application.pk)
        if application.status not in SCHEDULABLE_STATUSES:
            raise ValidationError({"application": translate(self.request, "not_shortlisted")})

        if not is_interview_employer(
            self.request.user,
            SimpleNamespace(application=application),
        ):
            raise PermissionDenied(
                translate(self.request, "schedule_own_only")
            )

        interview = serializer.save(application=application)
        mark_applications_interview(
            interview.application,
            self.request.user,
            interview,
        )
        queue_after_commit(notify_interview_scheduled, str(interview.pk))

    def perform_update(self, serializer):
        old_date = serializer.instance.date
        old_start = serializer.instance.start_time
        interview = serializer.save()

        if (interview.date, interview.start_time) != (old_date, old_start):
            interview.confirmed_at = None
            interview.reminder_sent_at = None
            interview.save(
                update_fields=["confirmed_at", "reminder_sent_at"]
            )
            queue_after_commit(
                notify_interview_rescheduled,
                str(interview.pk),
                str(old_date),
                f"{old_start:%H:%M}",
            )

    def perform_destroy(self, instance):
        if instance.status == Interview.Status.COMPLETED:
            raise ValidationError(
                translate(self.request, "cannot_delete_completed")
            )

        instance.delete()

    def _require_scheduled(self, interview):
        if interview.status != Interview.Status.SCHEDULED:
            return Response(
                {"detail": translate(self.request, "not_scheduled")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return None

    @action(detail=True, methods=["post"])
    @rate_limit(limit=30, period=3600, scope="interview-cancel")
    def cancel(self, request, pk=None):
        interview = self.get_object()
        error = self._require_scheduled(interview)

        if error:
            return error

        interview.status = Interview.Status.CANCELLED
        interview.save(update_fields=["status", "updated_at"])
        queue_after_commit(notify_interview_cancelled, str(interview.pk))

        return Response(self.get_serializer(interview).data)

    @action(detail=True, methods=["post"])
    @rate_limit(limit=30, period=3600, scope="interview-confirm")
    def confirm(self, request, pk=None):
        interview = self.get_object()
        error = self._require_scheduled(interview)

        if error:
            return error

        interview.confirmed_at = timezone.now()
        interview.save(update_fields=["confirmed_at", "updated_at"])

        return Response(self.get_serializer(interview).data)

    @action(detail=True, methods=["post"])
    @rate_limit(limit=30, period=3600, scope="interview-complete")
    def complete(self, request, pk=None):
        """Record the interview result."""
        interview = self.get_object()
        feedback = InterviewFeedbackSerializer(data=request.data)
        feedback.is_valid(raise_exception=True)

        with transaction.atomic():
            locked = Interview.objects.select_for_update().get(
                pk=interview.pk
            )
            error = self._require_scheduled(locked)

            if error:
                return error

            if (
                interview_start_datetime(locked.date, locked.start_time)
                > timezone.now()
            ):
                return Response(
                    {"detail": translate(request, "not_started")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            feedback.save(
                interview=locked,
                created_by=request.user,
            )
            locked.status = Interview.Status.COMPLETED
            locked.save(update_fields=["status", "updated_at"])

            interview = self.get_queryset().get(pk=interview.pk)

            return Response(self.get_serializer(interview).data)


class InterviewFeedbackViewSet(UserLanguageMixin, viewsets.ModelViewSet):
    """CRUD for interview results, only the emplyer owns the vacancy."""

    serializer_class = InterviewFeedbackManageSerializer

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return InterviewFeedbackManageReadSerializer
        return InterviewFeedbackManageSerializer
    pagination_class = CustomPageNumberPagination
    permission_classes = [IsEmployer]
    http_method_names = [
        "get", "post", "put", "patch", "delete", "head", "options"
    ]

    def get_queryset(self):
        return (
            InterviewFeedBack.objects.select_related(
                "interview__application__vacancy__company"
            ).filter(
                interview__application__vacancy__company__owner=self.request.user
            )
            .order_by("-created_at", "-pk")
        )

    # Feedback is not cached: it is rarely read, and a stale value is worse
    # than one extra query.
    # It is only rate-limited.

    @rate_limit(limit=100, period=3600, scope="feedback-list")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @rate_limit(limit=300, period=3600, scope="feedback-detail")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="feedback-create")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="feedback-update")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="feedback-delete")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        interview = serializer.validated_data["interview"]

        if not is_interview_employer(self.request.user, interview):
            raise PermissionDenied(
                translate(self.request, "feedback_add_own_only")
            )

        serializer.save(created_by=self.request.user)