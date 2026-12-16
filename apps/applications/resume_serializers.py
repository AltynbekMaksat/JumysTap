from rest_framework import serializers
from django.db import transaction
from .models import (
    Education,
    Experience,
    Resume,
    ResumeSkill,
    ResumeTranslation,
    Skill,
)
from .language import current_language, level_label, t


def validate_date_range(attrs, instance=None):
    start = attrs.get("start_date", getattr(instance, "start_date", None))
    end = attrs.get("end_date", getattr(instance, "end_date", None))

    if start and end and end < start:
        raise serializers.ValidationError(
            {"end_date": t("end_before_start")}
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
                t("cannot_move_record")
            )
        return resume


class EducationSerializer(ResumeChildSerializer):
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


class ExperienceSerializer(ResumeChildSerializer):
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

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError(t("skill_name_empty"))
        duplicates = Skill.objects.filter(name__iexact=name)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                t("skill_exists")
            )
        return name


class ResumeSkillSerializer(ResumeChildSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)
    level_display = serializers.SerializerMethodField()

    class Meta:
        model = ResumeSkill
        fields = [
            "id",
            "resume",
            "skill",
            "skill_name",
            "level",
            "level_display"
        ]
        validators = []

    def validate(self, attrs):
        resume = attrs.get("resume", getattr(self.instance, "resume", None))
        skill = attrs.get("skill", getattr(self.instance, "skill", None))

        duplicates = ResumeSkill.objects.filter(resume=resume, skill=skill)

        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                {"skill": t("skill_already_added")}
            )
        return attrs

    def get_level_display(self, obj):
        return level_label(obj.level) if obj.level else ""


class ResumeTranslationSerializer(ResumeChildSerializer):
    class Meta:
        model = ResumeTranslation
        fields = [
            "id",
            "resume",
            "language",
            "title",
            "summary"
        ]
        validators = []

    def validate(self, attrs):
        resume = attrs.get("resume", getattr(self.instance, "resume", None))
        language = attrs.get(
            "language", getattr(self.instance, "language", None)
        )

        if language == resume.language:
            raise serializers.ValidationError(
                {"language": t("translation_same_language")}
            )
        duplicates = ResumeTranslation.objects.filter(
            resume=resume, language=language
        )
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                {"language": t("translation_exists")}
            )
        return attrs


class ResumeReadSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    educations = EducationSerializer(many=True, read_only=True)
    experiences = ExperienceSerializer(many=True, read_only=True)
    skills = ResumeSkillSerializer(
        source="resume_skills", many=True, read_only=True
    )

    class Meta:
        model = Resume
        fields = [
            "id",
            "user",
            "title",
            "summary",
            "is_default",
            "language",
            "educations",
            "experiences",
            "skills",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        language = current_language()
        if language != instance.language:
            for translation in instance.translations.all():
                if translation.language == language:
                    data["title"] = translation.title
                    data["summary"] = translation.summary
                    data["shown_language"] = language
                    break
        data.setdefault("shown_language", instance.language)
        return data


class ResumeWriteSerializer(serializers.ModelSerializer):

    class Meta:
        model = Resume
        fields = ["title", "summary", "is_default", "language"]

    def validate_title(self, value):
        title = value.strip()
        if not title:
            raise serializers.ValidationError(t("title_empty"))
        return title

    @transaction.atomic
    def save(self, **kwargs):
        resume = super().save(**kwargs)
        if resume.is_default:
            Resume.objects.filter(
                user=resume.user, is_default=True
            ).exclude(pk=resume.pk).update(is_default=False)
        return resume


class EducationReadSerializer(EducationSerializer):
    resume = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta(EducationSerializer.Meta):
        read_only_fields = EducationSerializer.Meta.fields


class ExperienceReadSerializer(ExperienceSerializer):
    resume = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta(ExperienceSerializer.Meta):
        read_only_fields = ExperienceSerializer.Meta.fields


class SkillReadSerializer(SkillSerializer):
    class Meta(SkillSerializer.Meta):
        read_only_fields = SkillSerializer.Meta.fields


class ResumeSkillReadSerializer(ResumeSkillSerializer):
    resume = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta(ResumeSkillSerializer.Meta):
        read_only_fields = ResumeSkillSerializer.Meta.fields


class ResumeTranslationReadSerializer(ResumeTranslationSerializer):
    resume = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta(ResumeTranslationSerializer.Meta):
        read_only_fields = ResumeTranslationSerializer.Meta.fields
