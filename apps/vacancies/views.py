from settings.language import UserLanguageMixin
from typing import ClassVar

from base.cache import access_scope, cached_response, get_version
from django.db.models import Count, Q, prefetch_related_objects
from rest_framework import filters, viewsets, serializers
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


class JobCategoryViewSet(UserLanguageMixin, ActionSerializerMixin, viewsets.ModelViewSet):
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
            request.build_absolute_uri(),
        )
        return cached_response(
            cache_key, CATEGORY_TTL,
            lambda: super(JobCategoryViewSet, self).list(request, *args, **kwargs),
        )

    @rate_limit(limit=20, period=3600, scope="categories-write")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="categories-write")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="categories-write")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class VacancyQuerySerializer(serializers.Serializer):
    category = serializers.IntegerField(min_value=1, required=False)
    company = serializers.IntegerField(min_value=1, required=False)
    employment_type = serializers.ChoiceField(
        choices=Vacancy.EmploymentType.choices,
        required=False,
    )
    work_type = serializers.ChoiceField(
        choices=Vacancy.WorkType.choices,
        required=False,
    )
    is_active = serializers.BooleanField(required=False)
    salary_min = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    salary_max = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        required=False,
    )


class VacancyViewSet(UserLanguageMixin, ActionSerializerMixin, viewsets.ModelViewSet):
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
    ordering_fields: ClassVar[list] = [
        "created_at",
        "salary_min",
        "salary_max",
    ]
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
            queryset = queryset.filter(
                Q(is_active=True) | Q(company__owner=user)
            )
        else:
            queryset = queryset.filter(is_active=True)

        if self.action == "retrieve":
            return queryset.prefetch_related(None)

        if self.action != "list":
            return queryset

        query = VacancyQuerySerializer(
            data=self.request.query_params.dict()
        )
        query.is_valid(raise_exception=True)

        params = dict(query.validated_data)
        salary_min = params.pop("salary_min", None)
        salary_max = params.pop("salary_max", None)

        queryset = queryset.filter(**params)

        if salary_min is not None:
            queryset = queryset.filter(
                Q(salary_max__gte=salary_min)
                | Q(salary_min__gte=salary_min)
            )

        if salary_max is not None:
            queryset = queryset.filter(
                Q(salary_min__lte=salary_max)
                | Q(salary_max__lte=salary_max)
            )

        return queryset

    def _user_cache_scope(self, request) -> str:
        user = request.user
        if not user.is_authenticated:
            return "anon"
        return str(access_scope(user))

    @rate_limit(limit=120, period=60, scope="vacancies-list")
    def list(self, request, *args, **kwargs):
        lang = get_requested_language(request)
        version = get_vacancy_list_version()

        cache_key = make_cache_key(
            "list",
            version,
            lang,
            self._user_cache_scope(request),
            request.build_absolute_uri(),
        )

        return cached_response(
            cache_key,
            VACANCY_TTL,
            lambda: super(VacancyViewSet, self).list(
                request, *args, **kwargs
            ),
        )

    @rate_limit(limit=180, period=60, scope="vacancies-detail")
    def retrieve(self, request, *args, **kwargs):
        vacancy = self.get_object()
        pk = vacancy.pk
        lang = get_requested_language(request)
        version = get_vacancy_version(pk)

        cache_key = make_cache_key(
            "detail",
            pk,
            version,
            get_version("vacancies:related:version"),
            lang,
            self._user_cache_scope(request),
            request.get_full_path(),
        )

        def load():
            prefetch_related_objects(
                [vacancy],
                "translations",
                "category__translations",
            )
            serializer = self.get_serializer(vacancy)
            return Response(serializer.data)

        return cached_response(cache_key, VACANCY_TTL, load)

    @rate_limit(limit=20, period=3600, scope="vacancies-create")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=40, period=3600, scope="vacancies-update")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="vacancies-delete")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_update(self, serializer):
        company = serializer.validated_data.get(
            "company",
            serializer.instance.company,
        )
        self.check_company_owner(company)
        serializer.save()

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]
        self.check_company_owner(company)
        serializer.save()

    def check_company_owner(self, company):
        if company.owner != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied(
                translate_message(self.request, "vacancy_owner_only")
            )
