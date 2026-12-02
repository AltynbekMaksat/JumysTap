from typing import ClassVar

from django.core.exceptions import ValidationError as DjangoValidationError 
from rest_framework import filters, viewsets 
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser, IsAuthenticated

from apps.users.permissions import IsJobSeeker
from .models import Education, Experience, Resume, ResumeSkill, ResumeTranslation, Skill
from .permissions import ResumeItemPermission, ResumePermission
from .language import t 
from .resume_serializers import (
    EducationSerializer,
    ExperienceSerializer,
    ResumeSerializer,
    ResumeSkillSerializer,
    ResumeTranslationSerializer,
    SkillSerializer,
)

from settings.language import UserLanguageMixin

class ResumeViewSet(UserLanguageMixin, viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes:  ClassVar[list] = [ResumePermission]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == Role.EMPLOYER:
            queryset = Resume.objects.filter(
                applications__vacancy__company__owner = user
            ).distinct()
        else: 
            queryset = Resume.objects.filter(user=user)   
        return queryset.prefetch_related(
            "educations",
            "experiences",
            "resume_skills__skill",
            "translations",
        ) 

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)    

class ResumeChildViewSet(UserLanguageMixin, viewsets.ModelViewSet):
    permission_classes: ClassVar[list] = [ResumeItemPermission]
    model = None

    def get_queryset(self):
        queryset = self.model.objects.filter(
            resume__user = self.request.user
        ).select_related("resume")

        resume_id = self.request.query_params.get("resume")
        if resume_id:
            try:
                queryset = queryset.filter(resume_id=resume_id)
            except DjangoValidationError:
                raise ValidationError({"resume": "Invalid resume id"})
        return queryset

class EducationViewSet(ResumeChildViewSet):
    model = Education
    serializer_class = EducationSerializer

class ExperienceViewSet(ResumeChildViewSet):
    model = Experience
    serializer_class = ExperienceSerializer

class SkillViewSet(UserLanguageMixin, viewsets.ModelViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    filer_backends: ClassVar[list] = [filters.SearchFilter]
    search_fields: ClassVar[list] = ["name"]

    def get_permissions(self):
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAdminUser()]
        return [IsAuthenticated()]

class ResumeSkillViewSet(ResumeChildViewSet):
    model = ResumeSkill
    serializer_class = ResumeSkillSerializer

    def get_queryset(self):
        return super().get_queryset().select_related("skill")

class ResumeTranslationViewSet(ResumeChildViewSet):
    model = ResumeTranslation
    serializer_class = ResumeTranslationSerializer