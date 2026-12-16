from django.contrib import admin
from django.http import HttpRequest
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
    fields = ("language", "name", "description")


@admin.register(Company)
class CompanyAdmin(ModelAdmin):
    list_display = ("id", "name", "owner", "industry", "location", "created_at")
    search_fields = ("name", "location", "industry")
    list_filter = ("industry", "created_at")
    list_select_related = ("owner",)
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_per_page = 25
    inlines = (CompanyTranslationInline,)


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    list_display = ("id", "company", "user", "rating", "created_at")
    search_fields = ("company__name", "comment")
    list_filter = ("rating", "created_at")
    list_select_related = ("company", "user")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    list_per_page = 25

@admin.register(CompanyVerification)
class CompanyVerificationAdmin(ModelAdmin):
    list_display = (
        "id",
        "company",
        "status",
        "updated_at",
    )
    search_fields = ("company__name",)
    list_filter = ("status",)
    list_select_related = ("company",)
    readonly_fields = ("updated_at",)
    ordering = ("-updated_at",)
    list_per_page = 25


@admin.register(CompanyNotificationLog)
class CompanyNotificationLogAdmin(ModelAdmin):
    list_display = (
        "event_key",
        "recipient",
        "created_at",
    )
    search_fields = ("event_key", "recipient")
    list_filter = ("created_at",)
    readonly_fields = (
        "event_key",
        "recipient",
        "created_at",
    )
    ordering = ("-created_at",)
    list_per_page = 25

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: CompanyNotificationLog | None = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: CompanyNotificationLog | None = None) -> bool:
        return False

@admin.register(CompanyTranslation)
class CompanyTranslationAdmin(ModelAdmin):
    list_display = ("company", "language", "name")
    list_filter = ("language",)
    search_fields = ("company__name", "name", "description")
    list_select_related = ("company",)
    autocomplete_fields = ("company",)
