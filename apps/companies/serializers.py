from typing import ClassVar

from rest_framework import serializers

from .models import Company, Review


class CompanySerializer(serializers.ModelSerializer):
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
            raise serializers.ValidationError(
                "Company name must contain at least 2 characters."
            )
        
        return value
    
    def validate_industry(self, value: str) -> str:
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Industry cannot be empty."
            )
        
        return value

class ReviewSerializer(serializers.ModelSerializer):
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
            raise serializers.ValidationError(
                "Review comment cannot be empty."
            )
        
        return value
    
    def validate_rating(self, value: int) -> int:
        if not 1 <= value <= 5:
            raise serializers.ValidationError(
                "Rating must be between 1 and 5."
            )
        
        return value
