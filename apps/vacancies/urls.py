from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import JobCategoryViewSet, VacancyViewSet

app_name = "vacancies"

router = DefaultRouter()
router.register("categories", JobCategoryViewSet, basename="job-category")
router.register("", VacancyViewSet, basename="vacancy")

urlpatterns = [
    path("", include(router.urls)),
]
    # path("", VacancyListCreateView.as_view(), name="vacancy-list-create"),
    # path("<int:pk>/", VacancyDetailView.as_view(), name="vacancy-detail"),
