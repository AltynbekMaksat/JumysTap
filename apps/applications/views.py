from typing import ClassVar

from django.conf import settings
from django.core.cache import cache
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ErrorDetail, Throttled, ValidationError
from rest_framework.response import Response

from apps.users.models import Role
from settings.language import UserLanguageMixin
from settings.rate_limit import rate_limit

from .cache_utils import APPLICATION_TTL, get_user_version, make_cache_key
from .language import current_language, t
from .models import Application, ApplicationStatus
from .permissions import ApplicationPermission, CanChangeApplicationStatus
from .serializers import (
    ApplicationCreateSerializer,
    ApplicationReadSerializer,
    ApplicationStatusHistorySerializer,
    ApplicationStatusUpdateSerializer,
    ApplicationUpdateSerializer,
)

RATE_LIMITS = getattr(settings, "APPLICATION_RATE_LIMITS", {})
CREATE_LIMIT, CREATE_PERIOD = RATE_LIMITS.get("create", (10, 3600))
UPDATE_LIMIT, UPDATE_PERIOD = RATE_LIMITS.get("update", (30, 3600))
STATUS_LIMIT, STATUS_PERIOD = RATE_LIMITS.get("status", (60, 3600))
READ_LIMIT, READ_PERIOD = RATE_LIMITS.get("read", (300, 3600))


class ApplicationCacheMixin:
    def cached_response(self, request, prefix, callback):
        user = request.user
        key = make_cache_key(
            prefix,
            user.pk,
            get_user_version(user),
            current_language(),
            request.get_full_path(),
        )
        data = cache.get(key)
        if data is not None:
            response = Response(data)
            response["X-Cache"] = "HIT"
            return response

        response = callback()
        if response.status_code == 200:
            cache.set(key, response.data, APPLICATION_TTL)
        response["X-Cache"] = "MISS"
        return response


class ApplicationViewSet(
    UserLanguageMixin, ApplicationCacheMixin, viewsets.ModelViewSet
):
    filter_backends: ClassVar[list] = [filters.OrderingFilter]
    ordering_fields: ClassVar[list] = ["created_at", "updated_at", "status"]
    ordering: ClassVar[list] = ["-created_at"]

    def get_queryset(self):
        user = self.request.user
        queryset = Application.objects.select_related(
            "user", "vacancy__company", "resume"
        ).prefetch_related("status_history__changed_by")

        if user.is_staff:
            pass
        elif user.role == Role.EMPLOYER:
            queryset = queryset.filter(vacancy__company__owner=user)
        else:
            queryset = queryset.filter(user=user)

        return self.filter_by_params(queryset)

    def filter_by_params(self, queryset):
        params = self.request.query_params

        status_value = params.get("status")
        if status_value:
            if status_value not in ApplicationStatus.values:
                raise ValidationError({"status": t("unknown_status")})
            queryset = queryset.filter(status=status_value)

        vacancy = params.get("vacancy")
        if vacancy:
            if not vacancy.isdigit():
                raise ValidationError({"vacancy": t("vacancy_id_number")})
            queryset = queryset.filter(vacancy_id=vacancy)

        company = params.get("company")
        if company:
            if not company.isdigit():
                raise ValidationError({"company": t("company_id_number")})
            queryset = queryset.filter(vacancy__company_id=company)

        return queryset

    def get_permissions(self):
        if self.action == "change_status":
            return [CanChangeApplicationStatus()]
        return [ApplicationPermission()]

    def get_serializer_class(self):
        if self.action == "create":
            return ApplicationCreateSerializer
        if self.action in ("update", "partial_update"):
            return ApplicationUpdateSerializer
        if self.action == "change_status":
            return ApplicationStatusUpdateSerializer
        return ApplicationReadSerializer

    def read_response(self, application, status_code=200):
        serializer = ApplicationReadSerializer(
            application, context=self.get_serializer_context()
        )
        return Response(serializer.data, status=status_code)

    def handle_exception(self, exc):
        if isinstance(exc, Throttled):
            exc.detail = ErrorDetail(t("too_many_requests"), code="throttled")
        return super().handle_exception(exc)

    @rate_limit(
        limit=READ_LIMIT, period=READ_PERIOD, scope="applications-read"
    )
    def list(self, request, *args, **kwargs):
        return self.cached_response(
            request,
            "list",
            lambda: super(ApplicationViewSet, self).list(
                request, *args, **kwargs
            ),
        )

    @rate_limit(
        limit=READ_LIMIT, period=READ_PERIOD, scope="applications-read"
    )
    def retrieve(self, request, *args, **kwargs):
        return self.cached_response(
            request,
            "detail",
            lambda: super(ApplicationViewSet, self).retrieve(
                request, *args, **kwargs
            ),
        )

    @rate_limit(
        limit=CREATE_LIMIT, period=CREATE_PERIOD, scope="applications-create"
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)
        application = serializer.save()
        return self.read_response(application, status.HTTP_201_CREATED)

    @rate_limit(
        limit=UPDATE_LIMIT, period=UPDATE_PERIOD, scope="applications-update"
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @rate_limit(
        limit=UPDATE_LIMIT, period=UPDATE_PERIOD, scope="applications-update"
    )
    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return Response(ApplicationReadSerializer(self.get_object()).data)

    @action(detail=True, methods=["post"], url_path="status")
    @rate_limit(
        limit=STATUS_LIMIT, period=STATUS_PERIOD, scope="applications-status"
    )
    def change_status(self, request, pk=None):
        application = self.get_object()
        serializer = self.get_serializer(application, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        application = self.get_object()
        return Response(ApplicationReadSerializer(application).data)

    @action(detail=True, methods=["get"])
    @rate_limit(
        limit=READ_LIMIT, period=READ_PERIOD, scope="applications-read"
    )
    def history(self, request, pk=None):
        def load():
            application = self.get_object()
            serializer = ApplicationStatusHistorySerializer(
                application.status_history.all(), many=True
            )
            return Response(serializer.data)

        return self.cached_response(request, "history", load)
