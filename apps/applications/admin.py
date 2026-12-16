from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import (
    Application,
    ApplicationNotificationLog,
    ApplicationStatusHistory,
    Education,
    Experience,
    Resume,
    ResumeSkill,
    ResumeTranslation,
    Skill,
)


class ResumeTranslationInline(TabularInline):
    model = ResumeTranslation
    extra = 0
    fields = ("language", "title", "summary")


class EducationInline(admin.TabularInline):
    model = Education
    extra = 0
    fields = (
        "institution",
        "degree",
        "field_of_study",
        "start_date",
        "end_date",
    )


class ExperienceInline(admin.TabularInline):
    model = Experience
    extra = 0
    fields = ("company_name", "position", "start_date", "end_date")


class ResumeSkillInline(admin.TabularInline):
    model = ResumeSkill
    extra = 0
    fields = ("skill", "level")
    autocomplete_fields = ("skill",)


class ApplicationStatusHistoryInline(TabularInline):
    model = ApplicationStatusHistory
    extra = 0
    fields = ("status", "changed_by", "changed_at", "comment")
    readonly_fields = fields
    can_delete = False

    def has_add_permission(self, request, obj=None) -> bool:
        return False


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "is_default", "created_at", "updated_at",)
    list_filter = ("is_default", "created_at")
    search_fields = ("title", "user__username", "user__email")
    list_select_related = ("user",)
    autocomplete_fields = ("user",)
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = (
        ResumeTranslationInline,
        EducationInline,
        ExperienceInline,
        ResumeSkillInline,
    )


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("institution", "degree", "field_of_study", "resume",)
    list_filter = ("degree",)
    search_fields = ("institution", "degree", "field_of_study")
    list_select_related = ("resume__user",)
    autocomplete_fields = ("resume",)
    readonly_fields = ("id",)


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "position",
        "start_date",
        "end_date",
        "resume",
    )
    search_fields = ("company_name", "position")
    autocomplete_fields = ("resume",)
    readonly_fields = ("id",)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)
    readonly_fields = ("id",)


@admin.register(ResumeSkill)
class ResumeSkillAdmin(admin.ModelAdmin):
    list_display = ("resume", "skill", "level")
    list_filter = ("level",)
    search_fields = ("resume__title", "skill__name")
    list_select_related = ("resume__user", "skill")
    autocomplete_fields = ("resume", "skill")
    readonly_fields = ("id",)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "vacancy",
        "resume",
        "status",
        "created_at",
        "updated_at",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "user__username",
        "user__email",
        "vacancy__title",
        "resume__title",
    )
    list_select_related = ("user", "vacancy", "resume__user")
    autocomplete_fields = ("user", "vacancy", "resume")
    readonly_fields = ("id", "created_at", "updated_at")
    data_hierarchy = "created_at"
    inlines = (ApplicationStatusHistoryInline,)


@admin.register(ApplicationStatusHistory)
class ApplicationStatusHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "application",
        "status",
        "changed_by",
        "changed_at",
    )
    list_filter = ("status", "changed_at")
    search_fields = (
        "application__user__username",
        "application__vacancy__title",
        "changed_by__username",
        "comment",
    )
    list_select_related = (
        "application__user",
        "application__vacancy",
        "changed_by",
    )
    readonly_fields = ("id", "changed_at")


@admin.register(ApplicationNotificationLog)
class ApplicationNotificationLogAdmin(ModelAdmin):
    list_display = ("event_key", "recipient", "created_at")
    search_fields = ("event_key", "recipient")
    readonly_fields = ("event_key", "recipient", "created_at")

    def has_add_permission(self, request) -> bool:
        return False


@admin.register(ResumeTranslation)
class ResumeTranslationAdmin(ModelAdmin):
    list_display = ("resume", "language", "title")
    list_filter = ("language",)
    search_fields = ("resume__title", "title", "summary")
    list_select_related = ("resume",)
    autocomplete_fields = ("resume",)
