import asyncio
import unittest
from unittest.mock import patch

from app.security_middleware import SecurityMiddleware


class DummyRequest:
    def __init__(self, headers=None):
        self.headers = headers or {}


class DummyResponse:
    def __init__(self):
        self.headers = {}


class SecurityMiddlewareUnitTests(unittest.TestCase):
    def test_invalid_content_length_returns_400(self):
        middleware = SecurityMiddleware(lambda scope, receive, send: None)
        request = DummyRequest({"content-length": "abc"})

        async def next_response(_):
            return DummyResponse()

        async def run():
            response = await middleware.dispatch(request, next_response)
            self.assertEqual(response.status_code, 400)
            self.assertIn("X-Request-ID", response.headers)

        asyncio.run(run())

    def test_oversized_content_length_returns_413(self):
        with patch.dict(
            "os.environ",
            {"VITANUSA_MAX_REQUEST_BYTES": "100"},
        ):
            middleware = SecurityMiddleware(lambda scope, receive, send: None)

        request = DummyRequest({"content-length": "101"})

        async def next_response(_):
            return DummyResponse()

        async def run():
            response = await middleware.dispatch(request, next_response)
            self.assertEqual(response.status_code, 413)
            self.assertIn("X-Request-ID", response.headers)

        asyncio.run(run())

    def test_security_headers_are_added(self):
        middleware = SecurityMiddleware(lambda scope, receive, send: None)
        request = DummyRequest()

        async def next_response(_):
            return DummyResponse()

        async def run():
            response = await middleware.dispatch(request, next_response)
            self.assertEqual(
                response.headers["X-Content-Type-Options"],
                "nosniff",
            )
            self.assertEqual(
                response.headers["X-Frame-Options"],
                "DENY",
            )
            self.assertEqual(
                response.headers["Referrer-Policy"],
                "no-referrer",
            )
            self.assertEqual(
                response.headers["Cache-Control"],
                "no-store",
            )
            self.assertRegex(
                response.headers["X-Request-ID"],
                r"^[0-9a-f]{32}$",
            )

        asyncio.run(run())

    def test_hsts_header_added_in_production(self):
        with patch.dict("os.environ", {"APP_ENV": "production"}):
            middleware = SecurityMiddleware(lambda scope, receive, send: None)
            request = DummyRequest()

            async def next_response(_):
                return DummyResponse()

            async def run():
                response = await middleware.dispatch(request, next_response)
                self.assertEqual(
                    response.headers["Strict-Transport-Security"],
                    "max-age=31536000; includeSubDomains",
                )

            asyncio.run(run())

    def test_hsts_header_absent_outside_production(self):
        with patch.dict("os.environ", {"APP_ENV": "development"}):
            middleware = SecurityMiddleware(lambda scope, receive, send: None)
            request = DummyRequest()

            async def next_response(_):
                return DummyResponse()

            async def run():
                response = await middleware.dispatch(request, next_response)
                self.assertNotIn("Strict-Transport-Security", response.headers)

            asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
