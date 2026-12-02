from django.contrib import admin
from .models import Application, ApplicationStatusHistory
from unfold.admin import ModelAdmin
# Register your models here.

class ApplicationStatusHistoryInline(admin.TabularInline):
    model = ApplicationStatusHistory
    extra = 0
    readonly_fields = ("status", "changed_by", "changed_at", "comment")
    can_delete = False

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    inlines = [ApplicationStatusHistoryInline]
    list_display = ("id", "user", "vacancy", "resume", "status", "cover_letter", "created_at", "updated_at")
    list_filter = ("status", "created_at")

