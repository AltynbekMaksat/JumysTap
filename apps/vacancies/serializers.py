from rest_framework import serializers
from .models import JobCategory, Vacancy
from typing import ClassVar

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
            "updated_at"
        ]
    def validate_name(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                "Category name must be at least 2 characters long."
            )
        return value

class VacancySerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source='company.name',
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
            "updated_at"
        ]
        read_only_fields: ClassVar[list] = [
            "id",
            "company_name",
            "category_name",
            "created_at",
            "updated_at"
        ]

    def validate_title(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                "Vacancy title must be at least 2 characters long."
            )
        return value
    def validate_description(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Vacancy description cannot be empty.")
        return value
    def validate(self, attrs: dict) -> dict:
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
                {"salary_min": "Minimum salary cannot be negative."}
            )
        if salary_max is not None and salary_max < 0:
            raise serializers.ValidationError(
                {"salary_max": "Maximum salary cannot be negative."}
            )
        if(
            salary_min is not None
            and salary_max is not None
            and salary_min > salary_max
        ):
            raise serializers.ValidationError(
                {"salary_max": "Maximum salary must be greater than or equal to minimum salary."}
            )
        return attrs