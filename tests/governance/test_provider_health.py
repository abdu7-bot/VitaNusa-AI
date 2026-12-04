from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.provider_router.health import (  # noqa: E402
    HealthCheckResult,
    ProviderHealthChecker,
    VALID_HEALTH_STATUSES,
)
from scripts.provider_router.registry import ProviderRegistry, ProviderSpec  # noqa: E402


class ProviderHealthCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = ProviderRegistry(
            [
                ProviderSpec("kilo-primary", "kilo", "auto_free", 10),
                ProviderSpec("copilot-1", "copilot", "daily_free", 20),
                ProviderSpec("disabled-slot", "codex", "monthly_free", 30, enabled=False),
            ]
        )

    def test_healthy_and_degraded_latency(self) -> None:
        ticks = iter([10.0, 10.1, 20.0, 22.0])  # 100ms, then 2000ms
        checker = ProviderHealthChecker(
            self.registry,
            degraded_threshold_ms=500.0,
            clock=lambda: datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc),
            timer=lambda: next(ticks),
        )
        checker.register_probe("kilo-primary", lambda _spec: (True, "ready"))

        first = checker.check("kilo-primary")
        self.assertEqual(first.status, "healthy")
        self.assertAlmostEqual(first.latency_ms, 100.0, places=2)
        self.assertTrue(checker.is_available("kilo-primary"))

        second = checker.check("kilo-primary")
        self.assertEqual(second.status, "degraded")
        self.assertEqual(second.error_code, "high_latency")
        self.assertTrue(checker.is_available("kilo-primary"))

    def test_negative_cases_unregistered_disabled_missing_probe_and_failure(self) -> None:
        checker = ProviderHealthChecker(self.registry)
        checker.register_probe("kilo-primary", lambda _spec: (False, "503 unavailable"))

        def exploding_probe(_spec: ProviderSpec) -> bool:
            raise RuntimeError("secret-token-should-not-leak")

        checker.register_probe("copilot-1", exploding_probe)

        missing = checker.check("no-such-provider")
        self.assertEqual(missing.status, "unknown")
        self.assertEqual(missing.error_code, "unregistered_provider")
        self.assertFalse(checker.is_available("no-such-provider"))

        disabled = checker.check("disabled-slot")
        self.assertEqual(disabled.status, "unhealthy")
        self.assertEqual(disabled.error_code, "provider_disabled")
        self.assertFalse(checker.is_available("disabled-slot"))

        failed = checker.check("kilo-primary")
        self.assertEqual(failed.status, "unhealthy")
        self.assertEqual(failed.error_code, "probe_failed")

        crashed = checker.check("copilot-1")
        self.assertEqual(crashed.status, "unhealthy")
        self.assertEqual(crashed.error_code, "probe_exception")
        self.assertNotIn("secret-token-should-not-leak", crashed.detail)

        self.registry.register(ProviderSpec("no-probe", "agy", "monthly_free", 40))
        unconfigured = checker.check("no-probe")
        self.assertEqual(unconfigured.status, "unknown")
        self.assertEqual(unconfigured.error_code, "probe_not_configured")

    def test_rolling_error_rate_check_all_and_summary(self) -> None:
        checker = ProviderHealthChecker(self.registry, history_window=4)
        outcomes = iter([True, False, True, False])
        checker.register_probe("kilo-primary", lambda _spec: next(outcomes))
        checker.register_probe("copilot-1", lambda _spec: True)

        for _ in range(4):
            checker.check("kilo-primary")
        self.assertAlmostEqual(checker.error_rate("kilo-primary"), 0.5)

        all_enabled = checker.check_all(enabled_only=True)
        self.assertEqual(sorted(all_enabled.keys()), ["copilot-1", "kilo-primary"])
        self.assertTrue(all(res.status in VALID_HEALTH_STATUSES for res in all_enabled.values()))

        summary = checker.summary()
        self.assertIn("kilo-primary", summary)
        self.assertIn("copilot-1", summary)
        self.assertIsInstance(HealthCheckResult.to_dict(checker.last_result("copilot-1")), dict)


if __name__ == "__main__":
    unittest.main()
