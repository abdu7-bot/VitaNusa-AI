from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.provider_router.circuit_breaker import (  # noqa: E402
    CircuitBreakerConfig,
    CircuitBreakerRegistry,
    VALID_CIRCUIT_STATES,
)


class ProviderCircuitBreakerTests(unittest.TestCase):
    def test_config_validation_and_valid_states(self) -> None:
        self.assertEqual(VALID_CIRCUIT_STATES, frozenset({"closed", "open", "half_open"}))
        with self.assertRaises(ValueError):
            CircuitBreakerConfig(failure_threshold=0)
        with self.assertRaises(ValueError):
            CircuitBreakerConfig(recovery_timeout_seconds=0)
        with self.assertRaises(ValueError):
            CircuitBreakerConfig(half_open_max_probes=0)

    def test_closed_open_half_open_recovery_cycle(self) -> None:
        now = [100.0]
        registry = CircuitBreakerRegistry(
            CircuitBreakerConfig(
                failure_threshold=2,
                recovery_timeout_seconds=10.0,
                half_open_max_probes=1,
                success_threshold=1,
            ),
            clock=lambda: now[0],
            wall_clock=lambda: datetime(2026, 12, 4, 3, 0, tzinfo=timezone.utc),
        )

        self.assertTrue(registry.allow_request("kilo-primary"))
        snap1 = registry.record_failure("kilo-primary")
        self.assertEqual(snap1.state, "closed")
        self.assertTrue(registry.allow_request("kilo-primary"))

        snap2 = registry.record_failure("kilo-primary")
        self.assertEqual(snap2.state, "open")
        self.assertAlmostEqual(snap2.retry_after_seconds, 10.0)
        self.assertFalse(registry.allow_request("kilo-primary"))

        # Advance past recovery timeout -> transitions to half_open with 1 probe slot
        now[0] = 110.5
        self.assertTrue(registry.allow_request("kilo-primary"))
        self.assertEqual(registry.get_snapshot("kilo-primary").state, "half_open")
        self.assertFalse(registry.allow_request("kilo-primary"))  # probe cap reached

        # Probe fails -> immediately re-opens
        snap3 = registry.record_failure("kilo-primary")
        self.assertEqual(snap3.state, "open")
        self.assertFalse(registry.allow_request("kilo-primary"))

        # Wait again, probe succeeds -> closes circuit
        now[0] = 121.0
        self.assertTrue(registry.allow_request("kilo-primary"))
        snap4 = registry.record_success("kilo-primary")
        self.assertEqual(snap4.state, "closed")
        self.assertEqual(snap4.consecutive_failures, 0)
        self.assertTrue(registry.allow_request("kilo-primary"))

    def test_summary_and_reset(self) -> None:
        registry = CircuitBreakerRegistry(CircuitBreakerConfig(failure_threshold=1), clock=lambda: 50.0)
        registry.record_failure("copilot-1")
        self.assertIn("copilot-1", registry.summary())
        self.assertEqual(registry.summary()["copilot-1"]["state"], "open")

        registry.reset("copilot-1")
        self.assertTrue(registry.allow_request("copilot-1"))
        self.assertEqual(registry.get_snapshot("copilot-1").state, "closed")


if __name__ == "__main__":
    unittest.main()
