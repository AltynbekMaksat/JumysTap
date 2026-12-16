from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import User


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class UserRegressionTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username="seeker", email="seeker@test.com", role="job_seeker")
        self.client.force_authenticate(self.user)

    def test_self_update_cannot_change_role(self):
        self.client.patch(reverse("users:user_me"), {"role": "employer"})
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, "job_seeker")
