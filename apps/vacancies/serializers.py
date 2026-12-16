from typing import Any, ClassVar

from rest_framework import serializers
from django.utils.translation import gettext as _

from .language import get_requested_language, translate_message
from .models import JobCategory, JobCategoryTranslation, Vacancy, VacancyTranslation


class JobCategoryTranslationReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobCategoryTranslation
        fields: ClassVar[list[str]] = ["language", "name", "description"]


class JobCategoryReadSerializer(serializers.ModelSerializer):
    translations = JobCategoryTranslationReadSerializer(many=True, read_only=True)
    vacancies_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = JobCategory
        fields: ClassVar[list[str]] = [
            "id",
            "name",
            "description",
            "vacancies_count",
            "translations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def to_representation(self, instance: JobCategory) -> dict[str, Any]:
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


class JobCategoryWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobCategory
        fields: ClassVar[list[str]] = ["id", "name", "description"]
        read_only_fields: ClassVar[list[str]] = ["id"]

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                translate_message(self.context.get("request"), "category_name_short")
            )
        return value


class VacancyTranslationReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = VacancyTranslation
        fields: ClassVar[list[str]] = ["language", "title", "description", "requirements"]


class VacancyLocalizationMixin:
    def _localize_vacancy_data(
        self,
        instance: Vacancy,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        language = get_requested_language(self.context.get("request"))  # type: ignore[attr-defined]
        if language != "en":
            translation = next(
                (t for t in instance.translations.all() if t.language == language),
                None,
            )
            if translation is not None:
                data["title"] = translation.title
                if "description" in data:
                    data["description"] = translation.description
                if "requirements" in data and translation.requirements:
                    data["requirements"] = translation.requirements

            cat_translation = next(
                (
                    t
                    for t in instance.category.translations.all()
                    if t.language == language
                ),
                None,
            )
            if cat_translation is not None and "category_name" in data:
                data["category_name"] = cat_translation.name
        return data


class VacancyListSerializer(VacancyLocalizationMixin, serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Vacancy
        fields: ClassVar[list[str]] = [
            "id",
            "company",
            "company_name",
            "category",
            "category_name",
            "title",
            "employment_type",
            "work_type",
            "location",
            "salary_min",
            "salary_max",
            "is_active",
            "expires_at",
            "created_at",
        ]
        read_only_fields = fields

    def to_representation(self, instance: Vacancy) -> dict[str, Any]:
        data = super().to_representation(instance)
        return self._localize_vacancy_data(instance, data)


class VacancyDetailSerializer(VacancyLocalizationMixin, serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    translations = VacancyTranslationReadSerializer(many=True, read_only=True)

    class Meta:
        model = Vacancy
        fields: ClassVar[list[str]] = [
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
            "translations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def to_representation(self, instance: Vacancy) -> dict[str, Any]:
        data = super().to_representation(instance)
        return self._localize_vacancy_data(instance, data)


class VacancyWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vacancy
        fields: ClassVar[list[str]] = [
            "id",
            "company",
            "category",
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
        ]
        read_only_fields: ClassVar[list[str]] = ["id"]

    def validate_company(self, company):
        if self.instance is not None and company.pk != self.instance.company_id:
            raise serializers.ValidationError(_("The company of an existing vacancy cannot be changed."))
        return company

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

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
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


JobCategorySerializer = JobCategoryReadSerializer
VacancySerializer = VacancyDetailSerializer