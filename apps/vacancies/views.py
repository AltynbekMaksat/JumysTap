from decimal import Decimal, InvalidOperation
from typing import ClassVar
from django.db.models import Q
from rest_framework import filters, permissions, viewsets
from rest_framework.exceptions import PermissionDenied

from .models import JobCategory, Vacancy
from .serializers import JobCategorySerializer,  VacancySerializer

class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)

class JobCategoryViewSet(viewsets.ModelViewSet):
    queryset = JobCategory.objects.all()
    serializer_class = JobCategorySerializer
    permission_classes: ClassVar[list] = [IsAdminOrReadOnly]
    filter_backends: ClassVar[list] = [filters.SearchFilter, filters.OrderingFilter]
    search_fields: ClassVar[list] = ["name", "description"]
    ordering_fields: ClassVar[list] = ["name", "created_at"]
    ordering: ClassVar[list] = ["name"]

class VacancyViewSet(viewsets.ModelViewSet):
    serializer_class = VacancySerializer
    permission_classes: ClassVar[list] = [permissions.IsAuthenticatedOrReadOnly]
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
        queryset = Vacancy.objects.select_related("company", "category").all()
        user = self.request.user

        if self.action in ("update", "partial_update", "destroy"):
            if user.is_authenticated and user.is_staff:
                return queryset
            if user.is_authenticated:
                return queryset.filter(company__owner=user)
            return queryset.none()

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
                "You can only create vacancies for your own company."
            )
        serializer.save()


# class VacancyListCreateView(generics.ListCreateAPIView):
#     queryset = Vacancy.objects.filter(is_active=True)
#     serializer_class = VacancySerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]
#     filter_backends = [filters.SearchFilter, filters.OrderingFilter]
#     search_fields = ["title", "description", "requirements", "location"]
#     ordering_fields = ["created_at", "salary_min", "salary_max"]
#     ordering = ["-created_at"]

#     def perform_create(self, serializer):
#         company = serializer.validated_data.get("company")

#         if company.owner != self.request.user:
#             raise PermissionDenied(
#                 "You can only create vacancies for your own company."
#             )
#         serializer.save()

# class VacancyDetailView(generics.RetrieveUpdateDestroyAPIView):
#     serializer_class = VacancySerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]

#     def get_queryset(self):
#         if self.request.method in ("PUT", "PATCH", "DELETE"):
#             return Vacancy.objects.filter(company__owner=self.request.user)
#         return Vacancy.objects.filter(is_active=True)