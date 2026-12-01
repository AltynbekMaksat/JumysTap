from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import Company, CompanyTranslation, Review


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
