from typing import ClassVar

from rest_framework import serializers

from .language import get_requested_language, translate_message
from .models import Company, Review


class CompanySerializer(serializers.ModelSerializer):
    industry = serializers.CharField(
        allow_blank=True,
        trim_whitespace=False,
    )

    class Meta:
        model = Company
        fields: ClassVar[list] = [
            "id",
            "owner",
            "name",
            "description",
            "industry",
            "location",
            "created_at",
            "updated_at",
        ]
        read_only_fields: ClassVar[list] = [
            "id",
            "owner",
            "created_at",
            "updated_at",
        ]

    def validate_name(self, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            request = self.context.get("request")
            raise serializers.ValidationError(
                translate_message(request, "company_name_short")
            )

        return value

    def validate_industry(self, value: str) -> str:
        value = value.strip()

        if not value:
            request = self.context.get("request")
            raise serializers.ValidationError(
                translate_message(request, "company_industry_required")
            )

        return value

    def to_representation(self, instance: Company) -> dict:
        data = super().to_representation(instance)

        request = self.context.get("request")
        language = get_requested_language(request)

        translation = instance.translations.filter(
            language=language,
        ).first()

        if translation is not None:
            data["name"] = translation.name
            data["description"] = translation.description

        return data


class ReviewSerializer(serializers.ModelSerializer):
    rating = serializers.IntegerField()
    comment = serializers.CharField(
        allow_blank=True,
        trim_whitespace=False,
    )

    class Meta:
        model = Review
        fields: ClassVar[list] = [
            "id",
            "company",
            "user",
            "rating",
            "comment",
            "created_at",
            "updated_at",
        ]
        read_only_fields: ClassVar[list] = [
            "id",
            "company",
            "user",
            "created_at",
            "updated_at",
        ]

    def validate_comment(self, value: str) -> str:
        value = value.strip()

        if not value:
            request = self.context.get("request")
            raise serializers.ValidationError(
                translate_message(request, "review_comment_required")
            )

        return value

    def validate_rating(self, value: int) -> int:
        if not 1 <= value <= 5:
            request = self.context.get("request")
            raise serializers.ValidationError(
                translate_message(request, "review_rating_invalid")
            )

        return value
