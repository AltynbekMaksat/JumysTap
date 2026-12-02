from typing import ClassVar

from django.core.exceptions import ValidationError as DjangoValidationError 
from rest_framework import filters, viewsets 
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser, IsAuthenticated

from apps.users.permissions import IsJobSeeker
from .models import Education, Experience, Resume, ResumeSkill, Skill
from .resume_serializers import (
    EducationSerializer,
    ExperienceSerializer,
    ResumeSerializer,
    ResumeSkillSerializer,
    SkillSerializer,
)

class ResumeViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes:  ClassVar[list] = [IsJobSeeker]
    
    def get_queryset(self):
        return (
            Resume.objects.filter(user=self.request.user)
            .prefetch_related(
                "educations",
                "experiences",
                "resume_skills__skill",
            )
        )
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)    

class ResumeChildViewSet(viewsets.ModelViewSet):
    permission_classes: ClassVar[list] = [IsJobSeeker]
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

class SkillViewSet(viewsets.ModelViewSet):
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