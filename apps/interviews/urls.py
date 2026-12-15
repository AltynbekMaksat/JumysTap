from rest_framework.routers import DefaultRouter

from .views import InterviewFeedbackViewSet, InterviewViewSet


router = DefaultRouter()
router.register("interviews", InterviewViewSet, basename="interview")
router.register(
    "interview-feedbacks",
    InterviewFeedbackViewSet,
    basename="interview-feedback",
)

urlpatterns = router.urls
