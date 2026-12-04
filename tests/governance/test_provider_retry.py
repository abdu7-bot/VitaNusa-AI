from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.provider_router.retry import (  # noqa: E402
    PermanentProviderError,
    ProviderCallError,
    RetryPolicy,
    compute_backoff_delay,
    execute_with_fallback,
)


class ProviderRetryFallbackTests(unittest.TestCase):
    def test_backoff_delay_exponential_and_capped(self) -> None:
        policy = RetryPolicy(max_attempts=4, base_delay_seconds=0.5, max_delay_seconds=1.5, backoff_multiplier=2.0)
        self.assertAlmostEqual(compute_backoff_delay(policy, 1), 0.5)
        self.assertAlmostEqual(compute_backoff_delay(policy, 2), 1.0)
        self.assertAlmostEqual(compute_backoff_delay(policy, 3), 1.5)  # capped

        jitter_policy = RetryPolicy(base_delay_seconds=1.0, max_delay_seconds=2.0, jitter_ratio=0.2)
        val = compute_backoff_delay(jitter_policy, 1, rng=random.Random(42))
        self.assertTrue(0.8 <= val <= 1.2)

    def test_transient_failure_retries_and_succeeds_on_second_attempt(self) -> None:
        sleeps: list[float] = []
        calls = {"n": 0}

        def call_fn(_pid: str) -> str:
            calls["n"] += 1
            if calls["n"] == 1:
                raise ProviderCallError("rate_limited", retryable=True)
            return "ok-on-retry"

        outcome = execute_with_fallback(
            ["kilo-primary"],
            call_fn,
            retry_policy=RetryPolicy(max_attempts=3, base_delay_seconds=0.2, max_delay_seconds=1.0),
            sleeper=sleeps.append,
        )
        self.assertTrue(outcome.success)
        self.assertEqual(outcome.selected_provider, "kilo-primary")
        self.assertEqual(outcome.result, "ok-on-retry")
        self.assertEqual(len(outcome.attempts), 2)
        self.assertEqual(sleeps, [0.2])

    def test_failover_after_exhausting_retries_and_immediate_permanent_failover(self) -> None:
        sleeps: list[float] = []
        events: list[tuple[str, str, bool]] = []

        def call_fn(pid: str) -> str:
            if pid == "kilo-primary":
                raise PermanentProviderError("auth_invalid", "no retry")
            if pid == "kilo-alt-1":
                raise ProviderCallError("timeout")
            return f"ok-{pid}"

        outcome = execute_with_fallback(
            ["kilo-primary", "kilo-alt-1", "copilot-1"],
            call_fn,
            retry_policy=RetryPolicy(max_attempts=2, base_delay_seconds=0.1, max_delay_seconds=1.0),
            sleeper=sleeps.append,
            on_failure=lambda pid, code, ret: events.append((pid, code, ret)),
        )
        self.assertTrue(outcome.success)
        self.assertEqual(outcome.selected_provider, "copilot-1")
        self.assertEqual(outcome.exhausted_providers, ("kilo-primary", "kilo-alt-1"))
        # kilo-primary failed permanently on attempt 1 (no sleep), kilo-alt-1 slept once before attempt 2
        self.assertEqual(sleeps, [0.1])
        self.assertEqual(events[0], ("kilo-primary", "auth_invalid", False))

    def test_guard_skip_and_all_providers_failed(self) -> None:
        outcome = execute_with_fallback(
            ["kilo-primary", "copilot-1"],
            lambda _pid: (_ for _ in ()).throw(RuntimeError("sensitive detail")),
            retry_policy=RetryPolicy(max_attempts=1, base_delay_seconds=0.0, max_delay_seconds=0.0),
            can_try=lambda pid: pid != "kilo-primary",
        )
        self.assertFalse(outcome.success)
        self.assertIsNone(outcome.selected_provider)
        self.assertEqual(outcome.exhausted_providers, ("kilo-primary", "copilot-1"))
        self.assertEqual(outcome.attempts[0].error_code, "skipped_by_guard")
        self.assertEqual(outcome.attempts[1].error_code, "unexpected_runtimeerror")
        self.assertNotIn("sensitive detail", str(outcome.to_dict()))


if __name__ == "__main__":
    unittest.main()
