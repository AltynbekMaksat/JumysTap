from rest_framework import serializers
from django.db import transaction
from .models import Education, Experience, Resume, ResumeSkill, Skill

def validate_date_range(attrs, instance=None):
    start = attrs.get("start_date", getattr(instance, "start_date", None))
    end = attrs.get("end_date", getattr(instance, "end_date", None))

    if start and end and end < start:
        raise serializers.ValidationError(
            {"end_date": "End date cannot be earlier than start date"}
        )
        return attrs

class OwnResumeField(serializers.PrimaryKeyRelatedField):
    def get_queryset(self):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return Resume.objects.none()
        return Resume.objects.filter(user=request.user)
class ResumeChildSerializer(serializers.ModelSerializer):
    resume = OwnResumeField()

    def validate_resume(self, resume):
        if self.instance is not None and resume.pk != self.instance.resume_id:
            raise serializers.ValidationError(
                "You cannot move this record to another resume"
            )
        return resume

class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = [
            "id",
            "resume",
            "institution",
            "degree",
            "field_of_study",
            "start_date",
            "end_date",
            "description",
        ]
    def validate(self, attrs):
        return validate_date_range(attrs, self.instance)

class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = [
            "id",
            "resume",
            "company_name",
            "position",
            "start_date",
            "end_date",
            "description",
        ]   
    def validate(self, attrs):
        return validate_date_range(attrs, self.instance)     

class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name"]       
    def validate_name(self, attrs):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Skill name cannot be empty")
        duplicates = Skill.objects.filter(name__iexact=name)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                "Skill with this name already exists"
            )
        return name 

class ResumeSkillSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)
    class Meta:
        model = ResumeSkill
        fields = [
            "id",
            "resume",
            "skill",
            "level",
        ]
        validators = []

    def validate_name(self, attrs):
        resume = attrs.get("resume", getattr(self.instance, "resume", None))
        skill = attrs.get("skill", getattr(self.instance, "skill", None))

        duplicates = ResumeSkill.objects.filter(resume=resume, skill=skill)

        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                {"skill": "This skill is already exists"}
            )
        return attrs


class ResumeSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    educations = EducationSerializer(many=True, read_only=True)
    experiences = ExperienceSerializer(many=True, read_only=True)
    skills = ResumeSkillSerializer(source="resume_skills", many=True, read_only=True)

    class Meta:
        model = Resume
        fields = [
            "id",
            "user",
            "title",
            "summary",
            "is_default",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["crated_at", "updated_at"]
    def validate_title(self, value):
        title = value.strip()
        if not title:
            raise serializers.ValidationError("Title cannot be empty")
        return title

    @transaction.atomic 
    def save(self, **kwargs):
        resume = super().save(**kwargs)

        if resume.is_default:
            Resume.objects.filter(user=resume.user, is_default=True).exclude(pk=resume.pk).update(is_default=False)
        return resume    