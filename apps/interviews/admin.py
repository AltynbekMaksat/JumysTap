from django.contrib import admin

from .models import Interview, InterviewFeedBack


class InterviewFeedBackInline(admin.StackedInline):
    model = InterviewFeedBack
    extra = 0
    raw_id_fields = ("created_by",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "application",
        "date",
        "start_time",
        "end_time",
        "type",
        "status",
    )
    list_filter = ("status", "type", "date")
    search_fields = (
        "application__user__username",
        "application__vacancy__title",
    )
    list_select_related = (
        "application__user",
        "application__vacancy",
    )
    date_hierarchy = "date"
    raw_id_fields = ("application",)
    readonly_fields = (
        "confirmed_at",
        "reminder_sent_at",
        "created_at",
        "updated_at",
    )
    inlines = [InterviewFeedBackInline]


@admin.register(InterviewFeedBack)
class InterviewFeedBackAdmin(admin.ModelAdmin):
    list_display = (
        "interview",
        "rating",
        "recommendation",
        "created_by",
        "created_at",
    )
    list_filter = ("rating", "recommendation")
    list_select_related = ("interview", "created_by")
    raw_id_fields = ("interview", "created_by")
    readonly_fields = ("created_at", "updated_at")