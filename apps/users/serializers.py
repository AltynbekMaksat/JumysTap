
import re

from django.utils.translation import gettext as _

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import JobSeekerProfile, User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
    )
    password_confirmation = serializers.CharField(
        write_only=True,
        required=True,
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "password",
            "password_confirmation",
            "first_name",
            "last_name",
            "role",
            "preferred_language",
        )
        read_only_fields = ("id",)

    def validate_email(self, value):
        value = value.lower().strip()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                _("A user with this email already exists.")
            )

        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirmation"]:
            raise serializers.ValidationError(
                {
                    "password_confirmation": (
                        _("Passwords do not match.")
                    )
                }
            )

        return attrs

    def create(self, validated_data):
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
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "role",
            "created_at",
            "updated_at",
        )

    def validate_email(self, value):
        value = value.lower().strip()

        queryset = User.objects.filter(email__iexact=value)

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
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

    def validate_phone(self, value):
        value = value.strip()

        if not re.fullmatch(r"\+7\d{10}", value):
            raise serializers.ValidationError(
                _("Enter a valid phone number in format +7XXXXXXXXXX.")
            )

        return value

    def validate_location(self, value):
        return value.strip()

    def validate_bio(self, value):
        return value.strip()


class UserReadSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        read_only_fields = UserSerializer.Meta.fields


class JobSeekerProfileReadSerializer(JobSeekerProfileSerializer):
    class Meta(JobSeekerProfileSerializer.Meta):
        read_only_fields = JobSeekerProfileSerializer.Meta.fields
