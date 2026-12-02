import uuid
from types import SimpleNamespace
from unittest.mock import patch

from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase
from rest_framework.exceptions import Throttled

from settings.rate_limit import _increment_counter, rate_limit


class RedisRateLimitTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.scope_prefix = f"users-redis-test-{uuid.uuid4().hex}"

    def make_request(
        self,
        user_id=None,
        ip_address="127.0.0.1",
    ):
        request = self.factory.get("/")
        request.META["REMOTE_ADDR"] = ip_address

        if user_id is None:
            request.user = SimpleNamespace(
                is_authenticated=False,
                pk=None,
            )
        else:
            request.user = SimpleNamespace(
                is_authenticated=True,
                pk=user_id,
            )

        return request

    def make_view(
        self,
        limit=2,
        period=60,
        identity_scope="user_or_ip",
        per_second=None,
        per_minute=None,
    ):
        scope = f"{self.scope_prefix}-{uuid.uuid4().hex}"

        @rate_limit(
            limit=limit,
            period=period,
            scope=scope,
            identity_scope=identity_scope,
            per_second=per_second,
            per_minute=per_minute,
        )
        def view(request):
            return "OK"

        return view

    def test_user_scope_blocks_excess_requests(self):
        view = self.make_view(identity_scope="user")

        request = self.make_request(user_id=1)

        self.assertEqual(view(request), "OK")
        self.assertEqual(view(request), "OK")

        with self.assertRaises(Throttled) as context:
            view(request)

        self.assertEqual(context.exception.status_code, 429)

    def test_user_scope_separates_different_users(self):
        view = self.make_view(
            limit=1,
            identity_scope="user",
        )

        user_one = self.make_request(user_id=1)
        user_two = self.make_request(user_id=2)

        self.assertEqual(view(user_one), "OK")
        self.assertEqual(view(user_two), "OK")

    def test_ip_scope_blocks_requests_from_same_ip(self):
        view = self.make_view(
            limit=1,
            identity_scope="ip",
        )

        request_one = self.make_request(
            user_id=1,
            ip_address="192.168.1.10",
        )
        request_two = self.make_request(
            user_id=2,
            ip_address="192.168.1.10",
        )

        self.assertEqual(view(request_one), "OK")

        with self.assertRaises(Throttled):
            view(request_two)

    def test_ip_scope_separates_different_ips(self):
        view = self.make_view(
            limit=1,
            identity_scope="ip",
        )

        request_one = self.make_request(
            ip_address="192.168.1.10",
        )
        request_two = self.make_request(
            ip_address="192.168.1.20",
        )

        self.assertEqual(view(request_one), "OK")
        self.assertEqual(view(request_two), "OK")

    def test_user_or_ip_scope_uses_authenticated_user(self):
        view = self.make_view(
            limit=1,
            identity_scope="user_or_ip",
        )

        request_one = self.make_request(
            user_id=10,
            ip_address="192.168.1.10",
        )
        request_two = self.make_request(
            user_id=10,
            ip_address="192.168.1.20",
        )

        self.assertEqual(view(request_one), "OK")

        with self.assertRaises(Throttled):
            view(request_two)

    def test_user_or_ip_scope_uses_ip_for_anonymous_users(self):
        view = self.make_view(
            limit=1,
            identity_scope="user_or_ip",
        )

        request_one = self.make_request(
            ip_address="192.168.1.10",
        )
        request_two = self.make_request(
            ip_address="192.168.1.10",
        )

        self.assertEqual(view(request_one), "OK")

        with self.assertRaises(Throttled):
            view(request_two)

    def test_per_second_limit(self):
        view = self.make_view(
            limit=None,
            period=None,
            per_second=1,
        )

        request = self.make_request(user_id=1)

        with patch("settings.rate_limit.time.time", return_value=1000):
            self.assertEqual(view(request), "OK")

            with self.assertRaises(Throttled):
                view(request)

    def test_per_minute_limit(self):
        view = self.make_view(
            limit=None,
            period=None,
            per_minute=1,
        )

        request = self.make_request(user_id=1)

        with patch("settings.rate_limit.time.time", return_value=1000):
            self.assertEqual(view(request), "OK")

            with self.assertRaises(Throttled):
                view(request)

    def test_redis_counter_increments(self):
        key = f"{self.scope_prefix}-counter"

        try:
            self.assertEqual(
                _increment_counter(key, timeout=60),
                1,
            )
            self.assertEqual(
                _increment_counter(key, timeout=60),
                2,
            )
            self.assertEqual(cache.get(key), 2)
        finally:
            cache.delete(key)