from typing import ClassVar

from rest_framework import serializers

from .language import get_requested_language, translate_message
from .models import JobCategory, Vacancy


class JobCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = JobCategory
        fields: ClassVar[list] = [
            "id",
            "name",
            "description",
            "created_at",
            "updated_at",
        ]
        read_only_fields: ClassVar[list] = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                translate_message(self.context.get("request"), "category_name_short")
            )
        return value

    def to_representation(self, instance: JobCategory) -> dict:
        data = super().to_representation(instance)
        language = get_requested_language(self.context.get("request"))
        if language != "en":
            translation = next(
                (t for t in instance.translations.all() if t.language == language),
                None,
            )
            if translation is not None:
                data["name"] = translation.name
                if translation.description:
                    data["description"] = translation.description
        return data


class VacancySerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )
    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    class Meta:
        model = Vacancy
        fields: ClassVar[list] = [
            "id",
            "company",
            "company_name",
            "category",
            "category_name",
            "title",
            "description",
            "requirements",
            "employment_type",
            "work_type",
            "location",
            "salary_min",
            "salary_max",
            "is_active",
            "expires_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields: ClassVar[list] = [
            "id",
            "company_name",
            "category_name",
            "created_at",
            "updated_at",
        ]

    def validate_title(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                translate_message(self.context.get("request"), "vacancy_title_short")
            )
        return value

    def validate_description(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError(
                translate_message(
                    self.context.get("request"),
                    "vacancy_description_empty",
                )
            )
        return value

    def validate(self, attrs: dict) -> dict:
        request = self.context.get("request")
        salary_min = attrs.get(
            "salary_min",
            getattr(self.instance, "salary_min", None),
        )
        salary_max = attrs.get(
            "salary_max",
            getattr(self.instance, "salary_max", None),
        )

        if salary_min is not None and salary_min < 0:
            raise serializers.ValidationError(
                {"salary_min": translate_message(request, "salary_min_negative")}
            )
        if salary_max is not None and salary_max < 0:
            raise serializers.ValidationError(
                {"salary_max": translate_message(request, "salary_max_negative")}
            )
        if (
            salary_min is not None
            and salary_max is not None
            and salary_min > salary_max
        ):
            raise serializers.ValidationError(
                {"salary_max": translate_message(request, "salary_range_invalid")}
            )

        return attrs

    def to_representation(self, instance: Vacancy) -> dict:
        data = super().to_representation(instance)
        language = get_requested_language(self.context.get("request"))
        if language != "en":
            translation = next(
                (t for t in instance.translations.all() if t.language == language),
                None,
            )
            if translation is not None:
                data["title"] = translation.title
                data["description"] = translation.description
                if translation.requirements:
                    data["requirements"] = translation.requirements

            cat_translation = next(
                (
                    t
                    for t in instance.category.translations.all()
                    if t.language == language
                ),
                None,
            )
            if cat_translation is not None:
                data["category_name"] = cat_translation.name

        return data