from typing import ClassVar

from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response 

from apps.users.models import Role 
from apps.users.permissions import IsJobSeeker

from .models import Application, ApplicationStatus
from .permissions import IsApplicationOwner, IsVacancyOwner
from .serializers import (
    ApplicationSerializer, 
    ApplicationUpdateSerializer,
    ApplicationStatusHistorySerializer,
    ApplicationStatusUpdateSerializer,

)
WITHDRAWABLE_STATUSES = {ApplicationStatus.APPLIED, ApplicationStatus.VIEWED}
class ApplicationViewSet(viewsets.ModelViewSet):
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

    def filters_by_params(self, queryset):
        params = self.request.query_params

        status_value = params.get("status")
        if status_value:
            if status_value not in ApplicationStatus.values:
                raise ValidationError({"status": "Unknown status"})
            queryset = queryset.filter(status=status_value)
        
        vacancy = params.get("vacancy")
        if vacancy:
            if not vacancy.isdigit():
                raise ValidationError({"vacancy": "Vacancy id must be a number"})
            queryset = queryset.filter(vacancy_id=vacancy)
        
        company = params.get("company")
        if company:
            if not company.isdigit():
                raise ValidationError({"company": "Company id must be a number"})
            queryset = queryset.filter(company_id=company)
        return queryset

    def get_permissions(self):
        if self.action == "create":
            return [IsJobSeeker()]
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAuthenticated(), IsApplicationOwner()]
        if self.action == "change_status":
            return [IsAuthenticated(), IsVacancyOwner()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action in ("update", "partial_update", "destroy"):
            return ApplicationUpdateSerializer
        if self.action == "change_status":
            return ApplicationStatusUpdateSerializer
        return ApplicationSerializer    
    
    def perform_update(self, serializer):
        if serializer.instance.status != ApplicationStatus.APPLIED:
            raise PermissionDenied(
                "You can edit the application only before it is viewed"
            )
        serializer.save()
    
    def perform_destroy(self, instance):
        if instance.status not in WITHDRAWABLE_STATUSES:
            raise PermissionDenied(
                "You cannot withdraw an application after an interview or a final decision"
            )
        instance.delete()
    
    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return Response(ApplicationSerializer(self.get_object()).data)
    
    @action(detail=True, methods=["post"], url_path="status")
    def change_status(self, request, pk=None):
        application = self.get_object()
        serializer = self.get_serializer(application, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        application = self.get_object()
        return Response(ApplicationSerializer(application).data)
    
    @action(detail=True,methods=["get"])
    def history(self, request, pk=None):
        application=self.get_object()
        serializer = ApplicationStatusHistorySerializer(
            application.status_history.all(), many=True
        )
        return Response(serializer.data)