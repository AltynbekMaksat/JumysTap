from rest_framework.permissions import BasePermission

class IsApplicationOwner(BasePermission):
    message = "Only the applicant can change this application"
    
    def has_object_permission(self, request, view, obj) -> bool:
        return obj.user_id == request.user.pk

class IsVacancyOwner(BasePermission):
    message = "Only the vacancy owner can change the application status"

    def has_object_permission(self, request, view, obj) -> bool:
        return obj.vacancy.company.owner_id == request.user.pk