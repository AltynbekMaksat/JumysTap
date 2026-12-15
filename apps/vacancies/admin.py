from django.contrib import admin
from typing import ClassVar
from .models import(
    JobCategory,
    JobCategoryTranslation,
    Vacancy,
    VacancyNotificationLog,
    VacancyTranslation,
)

class JobCategoryTranslationInLine(admin.TabularInline):
    model = JobCategoryTranslation
    extra = 1
    fields = ("language", "name", "description")

class VacancyTranslationInLine(admin.TabularInline):
    model = VacancyTranslation
    extra = 1
    fields = ("language", "title", "description", "requirements")

@admin.register(JobCategory)
class JobCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at", "updated_at")
    search_fields = ("name", "description", "translations__name")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)
    inlines: ClassVar[list] = [JobCategoryTranslationInLine]

@admin.register(Vacancy)
class VacancyAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "company",
        "category",
        "employment_type",
        "work_type",
        "salary_min",
        "salary_max",
        "is_active",
        "expires_at",
        "created_at",
    )
    list_filter = (
        "is_active",
        "employment_type",
        "work_type",
        "category",
        "created_at",
    )
    search_fields = (
        "title",
        "description",
        "requirements",
        "location",
        "company_name",
        "translations__title",
    )
    list_select_related = ("company", "category")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    date_hierarchy = "created_at"
    inlines = ClassVar[list] = [VacancyTranslationInLine]
    fieldsets = (
        (
            "Main Info",
            {
                "fields": (
                    "company",
                    "category",
                    "title",
                    "description",
                    "requirements",
                ),
            },
        ),
    (
        "Conditions & Compensation",
        {
            "fields": (
                "employment_type",
                "work_type",
                "location",
                "salary_min",
                "salary_max",
            ),
        },
    ),
    (
        "Status & Dates",
        {
            "fields": ("is_active", "expires_at", "created_at", "updated_at"),
        },
    ),
)

@admin.register(JobCategoryTranslation)
class JobCategoryTranslationAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "language", "name")
    list_filter = ("language",)
    search_fields = ("name", "category__name")
    list_select_related = ("category",)

@admin.register(VacancyTranslation)
class VacancyTranslationAdmin(admin.ModelAdmin):
    list_display = ("id", "vacancy", "language", "title")
    list_filter = ("language",)
    search_fields = ("title", "vacancy__title")
    list_select_related = ("vacancy",)

@admin.register(VacancyNotificationLog)
class VacancyNotificationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "event_key", "recipient", "created_at")
    list_filter = ("created_at",)
    search_fields = ("event_key", "recipient")
    readonly_fields = ("event_key", "recipient", "created_at")
    ordering = ("-created_at",)