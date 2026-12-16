from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin

from .models import JobSeekerProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    list_display = (
        "username",
        "email",
        "role",
        "is_active",
        "date_joined",
    )

    list_filter = ("role", "preferred_language", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name")

    fieldsets = BaseUserAdmin.fieldsets + (
        ("JumysTap", {"fields": ("role", "preferred_language")}),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("JumysTap", {"fields": ("email", "role", "preferred_language")}),
    )


@admin.register(JobSeekerProfile)
class JobSeekerProfileAdmin(ModelAdmin):
    list_display = (
        "user",
        "phone",
        "location",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "location",
    )

    list_filter = ("location",)

    readonly_fields = ("created_at", "updated_at")