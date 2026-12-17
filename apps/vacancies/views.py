from decimal import Decimal, InvalidOperation
from typing import ClassVar

from django.core.cache import cache
from django.db.models import Count, Q
from rest_framework import filters, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from base.mixins import ActionSerializerMixin
from settings.rate_limit import rate_limit

from .cache_utils import (
    CATEGORY_TTL,
    VACANCY_TTL,
    get_category_list_version,
    get_vacancy_list_version,
    get_vacancy_version,
    make_cache_key,
)
from .language import get_requested_language, translate_message
from .models import JobCategory, Vacancy
from .permissions import (
    IsAdminOrReadOnly,
    IsEmployerOrReadOnly,
    IsVacancyCompanyOwnerOrReadOnly,
)
from .serializers import (
    JobCategoryReadSerializer,
    JobCategoryWriteSerializer,
    VacancyDetailSerializer,
    VacancyListSerializer,
    VacancyWriteSerializer,
)


class JobCategoryViewSet(ActionSerializerMixin, viewsets.ModelViewSet):
    queryset = (
        JobCategory.objects.annotate(
            vacancies_count=Count("vacancies", filter=Q(vacancies__is_active=True))
        )
        .prefetch_related("translations")
        .all()
    )
    serializer_class = JobCategoryReadSerializer
    serializer_classes: ClassVar[dict] = {
        "read": JobCategoryReadSerializer,
        "write": JobCategoryWriteSerializer,
    }
    permission_classes: ClassVar[list] = [IsAdminOrReadOnly]
    filter_backends: ClassVar[list] = [filters.SearchFilter, filters.OrderingFilter]
    search_fields: ClassVar[list] = ["name", "description"]
    ordering_fields: ClassVar[list] = ["name", "created_at"]
    ordering: ClassVar[list] = ["name"]

    @rate_limit(limit=120, period=60, scope="categories-list")
    def list(self, request, *args, **kwargs):
        lang = get_requested_language(request)
        version = get_category_list_version()
        cache_key = make_cache_key(
            "categories:list",
            version,
            lang,
            request.META.get("QUERY_STRING", ""),
        )
        try:
            cached = cache.get(cache_key)
            if cached is not None:
                return Response(cached)
        except Exception:
            pass

        response = super().list(request, *args, **kwargs)
        try:
            cache.set(cache_key, response.data, CATEGORY_TTL)
        except Exception:
            pass
        return response

    @rate_limit(limit=20, period=3600, scope="categories-write")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="categories-write")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="categories-write")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="categories-write")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class VacancyViewSet(ActionSerializerMixin, viewsets.ModelViewSet):
    serializer_class = VacancyDetailSerializer
    serializer_classes: ClassVar[dict] = {
        "list": VacancyListSerializer,
        "retrieve": VacancyDetailSerializer,
        "write": VacancyWriteSerializer,
    }
    permission_classes: ClassVar[list] = [
        IsEmployerOrReadOnly,
        IsVacancyCompanyOwnerOrReadOnly,
    ]
    filter_backends: ClassVar[list] = [filters.SearchFilter, filters.OrderingFilter]
    search_fields: ClassVar[list] = [
        "title",
        "description",
        "requirements",
        "location",
        "company__name",
        "category__name",
    ]
    ordering_fields: ClassVar[list] = ["created_at", "salary_min", "salary_max"]
    ordering: ClassVar[list] = ["-created_at"]

    def get_queryset(self):
        queryset = (
            Vacancy.objects.select_related("company", "category")
            .prefetch_related("translations", "category__translations")
            .all()
        )
        user = self.request.user

        if user.is_authenticated and user.is_staff:
            pass
        elif user.is_authenticated:
            queryset = queryset.filter(Q(is_active=True) | Q(company__owner=user))
        else:
            queryset = queryset.filter(is_active=True)

        params = self.request.query_params

        category_id = params.get("category")
        if category_id and category_id.isdigit():
            queryset = queryset.filter(category_id=int(category_id))

        company_id = params.get("company")
        if company_id and company_id.isdigit():
            queryset = queryset.filter(company_id=int(company_id))

        employment_type = params.get("employment_type")
        if employment_type:
            queryset = queryset.filter(employment_type__iexact=employment_type)

        work_type = params.get("work_type")
        if work_type:
            queryset = queryset.filter(work_type__iexact=work_type)

        is_active = params.get("is_active")
        if is_active is not None:
            lowered = is_active.lower()
            if lowered in ("true", "1"):
                queryset = queryset.filter(is_active=True)
            elif lowered in ("false", "0"):
                queryset = queryset.filter(is_active=False)

        salary_min = params.get("salary_min")
        if salary_min:
            try:
                min_val = Decimal(salary_min)
                queryset = queryset.filter(
                    Q(salary_max__gte=min_val) | Q(salary_min__gte=min_val)
                )
            except InvalidOperation:
                pass

        salary_max = params.get("salary_max")
        if salary_max:
            try:
                max_val = Decimal(salary_max)
                queryset = queryset.filter(
                    Q(salary_min__lte=max_val) | Q(salary_max__lte=max_val)
                )
            except InvalidOperation:
                pass

        return queryset

    def _user_cache_scope(self, request) -> str:
        user = request.user
        if not user.is_authenticated:
            return "anon"
        if user.is_staff:
            return "staff"
        return f"user:{user.pk}"

    @rate_limit(limit=120, period=60, scope="vacancies-list")
    def list(self, request, *args, **kwargs):
        lang = get_requested_language(request)
        version = get_vacancy_list_version()
        cache_key = make_cache_key(
            "list",
            version,
            lang,
            self._user_cache_scope(request),
            request.META.get("QUERY_STRING", ""),
        )
        try:
            cached = cache.get(cache_key)
            if cached is not None:
                return Response(cached)
        except Exception:
            pass

        response = super().list(request, *args, **kwargs)
        try:
            cache.set(cache_key, response.data, VACANCY_TTL)
        except Exception:
            pass
        return response

    @rate_limit(limit=180, period=60, scope="vacancies-detail")
    def retrieve(self, request, *args, **kwargs):
        pk = kwargs.get("pk")
        lang = get_requested_language(request)
        version = get_vacancy_version(pk)
        cache_key = make_cache_key(
            "detail",
            pk,
            version,
            lang,
            self._user_cache_scope(request),
        )
        try:
            cached = cache.get(cache_key)
            if cached is not None:
                return Response(cached)
        except Exception:
            pass

        response = super().retrieve(request, *args, **kwargs)
        try:
            cache.set(cache_key, response.data, VACANCY_TTL)
        except Exception:
            pass
        return response

    @rate_limit(limit=20, period=3600, scope="vacancies-create")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=40, period=3600, scope="vacancies-update")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=40, period=3600, scope="vacancies-update")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="vacancies-delete")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")
        if company.owner != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied(
                translate_message(self.request, "vacancy_owner_only")
            )
        serializer.save()