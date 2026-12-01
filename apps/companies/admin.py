from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import (
    Company,
    CompanyNotificationLog,
    CompanyTranslation,
    CompanyVerification,
    Review,
)


class CompanyTranslationInline(TabularInline):
    model = CompanyTranslation
    extra = 1


@admin.register(Company)
class CompanyAdmin(ModelAdmin):
    list_display = ("id", "name", "owner", "industry", "created_at")
    search_fields = ("name", "location", "industry")
    inlines = (CompanyTranslationInline,)


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    list_display = ("id", "company", "user", "rating", "created_at")
    list_filter = ("rating",)

@admin.register(CompanyVerification)
class CompanyVerificationAdmin(ModelAdmin):
    list_display = (
        "id",
        "company",
        "status",
        "updated_at",
    )
    list_filter = ("status",)


@admin.register(CompanyNotificationLog)
class CompanyNotificationLogAdmin(ModelAdmin):
    list_display = (
        "event_key",
        "recipient",
        "created_at",
    )
    readonly_fields = (
        "event_key",
        "recipient",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
