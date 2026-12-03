from decimal import Decimal, InvalidOperation
from typing import ClassVar

from django.db.models import Q
from rest_framework import filters, viewsets
from rest_framework.exceptions import PermissionDenied

from .language import translate_message
from .models import JobCategory, Vacancy
from .permissions import (
    IsAdminOrReadOnly,
    IsEmployerOrReadOnly,
    IsVacancyCompanyOwnerOrReadOnly,
)
from .serializers import JobCategorySerializer, VacancySerializer


class JobCategoryViewSet(viewsets.ModelViewSet):
    queryset = JobCategory.objects.prefetch_related("translations").all()
    serializer_class = JobCategorySerializer
    permission_classes: ClassVar[list] = [IsAdminOrReadOnly]
    filter_backends: ClassVar[list] = [filters.SearchFilter, filters.OrderingFilter]
    search_fields: ClassVar[list] = ["name", "description"]
    ordering_fields: ClassVar[list] = ["name", "created_at"]
    ordering: ClassVar[list] = ["name"]


class VacancyViewSet(viewsets.ModelViewSet):
    serializer_class = VacancySerializer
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

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")
        if company.owner != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied(
                translate_message(self.request, "vacancy_owner_only")
            )
        serializer.save()