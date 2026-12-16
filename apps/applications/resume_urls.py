from rest_framework.routers import SimpleRouter

from .resume_views import (
    ExperienceViewSet,
    EducationViewSet,
    ResumeViewSet,
    ResumeSkillViewSet,
    ResumeTranslationViewSet,
    SkillViewSet,
)
router = SimpleRouter()
router.register("resumes", ResumeViewSet, basename="resume")
router.register("educations", EducationViewSet, basename="education")
router.register("experiences", ExperienceViewSet, basename="experience")
router.register("skills", SkillViewSet, basename="skill")
router.register("resume-skills", ResumeSkillViewSet, basename="resume-skill")
router.register(
    "resume-translations",
    ResumeTranslationViewSet,
    basename="resume-translation"
    )

urlpatterns = router.urls
