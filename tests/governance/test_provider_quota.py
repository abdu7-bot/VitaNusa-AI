from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.provider_router.quota import (  # noqa: E402
    QuotaPolicy,
    QuotaTracker,
    VALID_QUOTA_WINDOWS,
    period_key_for,
)


class ProviderQuotaTrackingTests(unittest.TestCase):
    def test_policy_validation_rejects_unbounded_and_invalid_values(self) -> None:
        with self.assertRaises(ValueError):
            QuotaPolicy("copilot-1", window="daily")  # neither limit set
        with self.assertRaises(ValueError):
            QuotaPolicy("copilot-1", window="weekly", limit_requests=10)
        with self.assertRaises(ValueError):
            QuotaPolicy("copilot-1", window="daily", limit_requests=-1)
        with self.assertRaises(ValueError):
            QuotaPolicy("copilot-1", window="daily", limit_requests=10, warn_ratio=0.0)
        self.assertEqual(VALID_QUOTA_WINDOWS, frozenset({"hourly", "daily", "monthly", "total"}))

    def test_fail_closed_when_unconfigured_and_rejects_negative_usage(self) -> None:
        tracker = QuotaTracker(require_explicit_policy=True)
        self.assertFalse(tracker.can_consume("copilot-1"))
        with self.assertRaises(KeyError):
            tracker.record_usage("copilot-1", requests=1)
        with self.assertRaises(ValueError):
            tracker.can_consume("copilot-1", requests=-1)
        with self.assertRaises(ValueError):
            tracker.record_usage("copilot-1", tokens=-5)

    def test_usage_warning_exhaustion_and_reset(self) -> None:
        now = datetime(2026, 12, 4, 8, 0, tzinfo=timezone.utc)
        tracker = QuotaTracker(clock=lambda: now)
        tracker.set_policy(
            QuotaPolicy("copilot-1", window="daily", limit_requests=5, limit_tokens=1000, warn_ratio=0.8)
        )

        self.assertTrue(tracker.can_consume("copilot-1", requests=1, tokens=200))
        snap = tracker.record_usage("copilot-1", requests=4, tokens=500)
        self.assertTrue(snap.warning)
        self.assertFalse(snap.exhausted)
        self.assertEqual(snap.remaining_requests, 1)
        self.assertEqual(snap.remaining_tokens, 500)

        self.assertFalse(tracker.can_consume("copilot-1", requests=2, tokens=100))
        self.assertTrue(tracker.can_consume("copilot-1", requests=1, tokens=500))

        snap2 = tracker.record_usage("copilot-1", requests=1, tokens=500)
        self.assertTrue(snap2.exhausted)
        self.assertEqual(snap2.remaining_requests, 0)
        self.assertEqual(snap2.remaining_tokens, 0)
        self.assertFalse(tracker.can_consume("copilot-1", requests=1))

        tracker.reset("copilot-1")
        self.assertTrue(tracker.can_consume("copilot-1", requests=1))

    def test_window_rollover_and_atomic_persistence(self) -> None:
        current = [datetime(2026, 12, 4, 10, 15, tzinfo=timezone.utc)]
        self.assertEqual(period_key_for("hourly", current[0]), "2026-12-04T10")
        self.assertEqual(period_key_for("daily", current[0]), "2026-12-04")
        self.assertEqual(period_key_for("monthly", current[0]), "2026-12")
        self.assertEqual(period_key_for("total", current[0]), "total")

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "quota_state.json"
            tracker = QuotaTracker(state_path=state_path, clock=lambda: current[0])
            tracker.set_policy(QuotaPolicy("codex-1", window="monthly", limit_requests=2))
            tracker.record_usage("codex-1", requests=2, tokens=300)
            self.assertFalse(tracker.can_consume("codex-1"))

            # Reload from disk in same month -> still exhausted
            reloaded = QuotaTracker(state_path=state_path, clock=lambda: current[0])
            self.assertFalse(reloaded.can_consume("codex-1"))
            self.assertEqual(reloaded.summary()["codex-1"]["used_requests"], 2)

            # Advance clock to next month -> automatic rollover restores quota
            current[0] = datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc)
            self.assertTrue(reloaded.can_consume("codex-1"))
            snap = reloaded.get_snapshot("codex-1")
            self.assertEqual(snap.period_key, "2027-01")
            self.assertEqual(snap.used_requests, 0)


if __name__ == "__main__":
    unittest.main()
