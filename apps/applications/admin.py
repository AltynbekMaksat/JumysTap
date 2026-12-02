from django.contrib import admin

# Register your models here.
list_display = ("company_name", "position", "start_date", "end_date", "resume")

list_display = ("resume", "skill", "level")
list_filter = ("filter")

