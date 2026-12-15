from types import SimpleNamespace
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.exceptions import Throttled
from rest_framework.response import Response

from settings.rate_limit import rate_limit

from . import signals
from .cache_utils import (
    InterviewCacheMixin,
    get_cache_version,
    invalidate_interview_cache,
)

LOCMEM = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "interviews-cache-tests",
    }
}


def make_user(pk, is_staff=False):
    return SimpleNamespace(pk=pk, is_staff=is_staff, is_authenticated=True)


def make_interview(applicant_id=2, owner_id=1):
    return SimpleNamespace(
        application=SimpleNamespace(
            user_id=applicant_id,
            vacancy=SimpleNamespace(company=SimpleNamespace(owner_id=owner_id)),
        )
    )


@override_settings(CACHES=LOCMEM)
class CacheTestCase(SimpleTestCase):
    def setUp(self):
        cache.clear()


class VersionTests(CacheTestCase):
    def test_invalidation_bumps_participants_and_staff_only(self):
        employer, seeker = make_user(1), make_user(2)
        stranger, staff = make_user(3), make_user(9, is_staff=True)
        before = {
            u.pk: get_cache_version(u)
            for u in (employer, seeker, stranger, staff)
        }

        invalidate_interview_cache(1, 2)

        self.assertEqual(get_cache_version(employer), before[1] + 1)
        self.assertEqual(get_cache_version(seeker), before[2] + 1)
        self.assertEqual(get_cache_version(staff), before[9] + 1)
        self.assertEqual(get_cache_version(stranger), before[3])  # untouched


class SignalTests(CacheTestCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(
            signals.transaction, "on_commit", side_effect=lambda fn: fn()
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_interview_change_invalidates_both_sides(self):
        employer, seeker = make_user(1), make_user(2)
        v_emp, v_seek = get_cache_version(employer), get_cache_version(seeker)

        signals.invalidate_on_interview_change(None, make_interview(2, 1))

        self.assertEqual(get_cache_version(employer), v_emp + 1)
        self.assertEqual(get_cache_version(seeker), v_seek + 1)

    def test_feedback_change_invalidates_interview_cache(self):
        employer = make_user(1)
        before = get_cache_version(employer)

        feedback = SimpleNamespace(interview=make_interview(2, 1))
        signals.invalidate_on_feedback_change(None, feedback)

        self.assertEqual(get_cache_version(employer), before + 1)


class KeyAndMixinTests(CacheTestCase):
    def make_view(self, user, path="/interviews/"):
        view = InterviewCacheMixin()
        view.request = SimpleNamespace(user=user, get_full_path=lambda: path)
        return view

    def key(self, user, lang="en", path="/interviews/"):
        with mock.patch(
            "apps.interviews.cache_utils.get_requested_language",
            return_value=lang,
        ):
            return self.make_view(user, path).interview_cache_key("list")

    def test_key_differs_per_user_language_and_path(self):
        base = self.key(make_user(1))
        self.assertNotEqual(base, self.key(make_user(2)))
        self.assertNotEqual(base, self.key(make_user(1), lang="ru"))
        self.assertNotEqual(base, self.key(make_user(1), path="/interviews/?page=2"))

    def test_key_changes_after_invalidation(self):
        user = make_user(1)
        old_key = self.key(user)
        invalidate_interview_cache(1)
        self.assertNotEqual(old_key, self.key(user))

    def test_second_call_is_served_from_cache(self):
        view = self.make_view(make_user(1))
        callback = mock.Mock(return_value=Response({"id": 1}))

        first = view.cache_response("k", 60, callback)
        second = view.cache_response("k", 60, callback)

        self.assertEqual(callback.call_count, 1)
        self.assertEqual(first.data, second.data)

    def test_errors_are_not_cached(self):
        view = self.make_view(make_user(1))
        callback = mock.Mock(return_value=Response({"detail": "x"}, status=400))

        view.cache_response("k", 60, callback)
        view.cache_response("k", 60, callback)

        self.assertEqual(callback.call_count, 2)


class RateLimitTests(CacheTestCase):
    class Dummy:
        @rate_limit(limit=2, period=60, scope="test-scope")
        def handler(self, request):
            return "ok"

    def request(self, pk):
        return SimpleNamespace(
            user=SimpleNamespace(is_authenticated=True, pk=pk), META={}
        )

    def test_blocks_after_limit(self):
        view, req = self.Dummy(), self.request(1)
        self.assertEqual(view.handler(req), "ok")
        self.assertEqual(view.handler(req), "ok")
        with self.assertRaises(Throttled):
            view.handler(req)

    def test_limit_is_per_user(self):
        view = self.Dummy()
        for _ in range(2):
            view.handler(self.request(1))
        self.assertEqual(view.handler(self.request(2)), "ok")