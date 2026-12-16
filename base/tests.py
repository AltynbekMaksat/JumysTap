from types import SimpleNamespace
from unittest.mock import Mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.response import Response

from base.cache import access_scope, cached_response, make_cache_key
from settings.language import get_requested_language, language_from_request


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class SharedInfrastructureTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_cache_key_distinguishes_parts_and_namespaces(self):
        self.assertNotEqual(make_cache_key("a", "list", "x:y", "z"), make_cache_key("a", "list", "x", "y:z"))
        self.assertNotEqual(make_cache_key("a", "list", 1), make_cache_key("b", "list", 1))

    def test_access_scope_changes_with_role(self):
        user = SimpleNamespace(pk=1, role="employer", is_staff=False)
        old = access_scope(user)
        user.role = "job_seeker"
        self.assertNotEqual(old, access_scope(user))

    def test_cached_response_marks_hits_and_misses(self):
        callback = Mock(return_value=Response({"id": 1}))
        self.assertEqual(cached_response("test", 60, callback)["X-Cache"], "MISS")
        self.assertEqual(cached_response("test", 60, callback)["X-Cache"], "HIT")
        callback.assert_called_once()

    def test_explicit_language_precedes_user_preference(self):
        user = SimpleNamespace(pk=1, is_authenticated=True, preferred_language="en")
        request = SimpleNamespace(GET={"lang": "kk"}, META={"HTTP_ACCEPT_LANGUAGE": "ru"}, user=user)
        self.assertEqual(get_requested_language(request), "kk")
        request.GET = {}
        self.assertEqual(get_requested_language(request), "ru")
        request.META = {}
        self.assertEqual(get_requested_language(request), "en")

    def test_accept_language_quality(self):
        request = SimpleNamespace(GET={}, META={"HTTP_ACCEPT_LANGUAGE": "ru;q=0.2,kk-KZ;q=0.9,en;q=0"})
        self.assertEqual(language_from_request(request), "kk")
