
"""
URL configuration for settings project.
"""

from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/users/", include("apps.users.urls")),
    path("api/companies/", include("apps.companies.urls")),
    path("api/vacancies/", include("apps.vacancies.urls")),
    path("api/applications/", include("apps.applications.urls")),
    path("api/interviews/", include("apps.interviews.urls")),
    path("api/", include("apps.applications.resume_urls")),
]
