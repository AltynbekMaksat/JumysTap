import re

from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .models import JobSeekerProfile, User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    password_confirmation = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "preferred_language",
            "password",
            "password_confirmation",
        )
        read_only_fields = ("id",)

    def validate_email(self, value: str) -> str:
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                _("A user with this email already exists.")
            )

        return value

    def validate(self, attrs: dict) -> dict:
        if attrs["password"] != attrs["password_confirmation"]:
            raise serializers.ValidationError(
                {
                    "password_confirmation": _(
                        "Passwords do not match."
                    )
                }
            )

        return attrs

    def create(self, validated_data: dict) -> User:
        validated_data.pop("password_confirmation")
        password = validated_data.pop("password")

        user = User(**validated_data)
        user.set_password(password)
        user.save()

        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "preferred_language",
        )
        read_only_fields = (
            "id",
            "username",
            "role",
        )

    def validate_email(self, value: str) -> str:
        value = value.strip().lower()

        users = User.objects.filter(email__iexact=value)

        if self.instance:
            users = users.exclude(pk=self.instance.pk)

        if users.exists():
            raise serializers.ValidationError(
                _("A user with this email already exists.")
            )

        return value


class JobSeekerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobSeekerProfile
        fields = (
            "id",
            "user",
            "phone",
            "location",
            "bio",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "user",
            "created_at",
            "updated_at",
        )

    def validate_phone(self, value: str) -> str:
        value = value.strip()

        if value and not re.fullmatch(r"\+?[0-9]{10,15}", value):
            raise serializers.ValidationError(
                _("Enter a valid phone number.")
            )

        return value

    def validate_location(self, value: str) -> str:
        value = value.strip()

        if len(value) > 255:
            raise serializers.ValidationError(
                _("Location cannot exceed 255 characters.")
            )

        return value

    def validate_bio(self, value: str) -> str:
        return value.strip()