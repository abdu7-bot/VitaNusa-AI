from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.provider_router.kilo import (  # noqa: E402
    ProviderExecutionResult,
    build_kilo_orchestrator,
)
from scripts.provider_router.quota import QuotaPolicy  # noqa: E402
from scripts.provider_router.retry import ProviderCallError, RetryPolicy  # noqa: E402


class KiloProviderIntegrationTests(unittest.TestCase):
    def test_kilo_primary_selected_first_and_records_quota(self) -> None:
        orchestrator = build_kilo_orchestrator()
        outcome = orchestrator.route("Audit route logic", capability="code", estimated_tokens=50, dry_run=True)
        self.assertTrue(outcome.success)
        self.assertEqual(outcome.selected_provider, "kilo-primary")
        self.assertEqual(outcome.result.status, "dry_run")
        snap = orchestrator.quota.get_snapshot("kilo-primary")
        self.assertEqual(snap.used_requests, 1)
        self.assertEqual(snap.used_tokens, 50)

    def test_kilo_primary_failure_trips_circuit_and_fails_over_to_alt1(self) -> None:
        def failing_primary(_spec, _prompt, _cap) -> ProviderExecutionResult:
            raise ProviderCallError("upstream_503", retryable=True)

        def ok_alt1(spec, _prompt, _cap) -> ProviderExecutionResult:
            return ProviderExecutionResult(spec.provider_id, "kilo", "ok", "handled-by-alt1", tokens_used=25, dry_run=False)

        orchestrator = build_kilo_orchestrator(
            runners={"kilo-primary": failing_primary, "kilo-alt-1": ok_alt1},
            retry_policy=RetryPolicy(max_attempts=2, base_delay_seconds=0.0, max_delay_seconds=0.0),
        )
        outcome = orchestrator.route("Implement handler", capability="code", dry_run=False)
        self.assertTrue(outcome.success)
        self.assertEqual(outcome.selected_provider, "kilo-alt-1")
        self.assertEqual(orchestrator.circuit_breaker.get_snapshot("kilo-primary").state, "open")

        # Next call skips kilo-primary immediately because circuit is open
        second = orchestrator.route("Second task", capability="code", dry_run=False)
        self.assertTrue(second.success)
        self.assertEqual(second.selected_provider, "kilo-alt-1")
        self.assertEqual(second.attempts[0].error_code, "skipped_by_guard")

    def test_quota_exhaustion_skips_primary_and_all_failed_returns_controlled_outcome(self) -> None:
        orchestrator = build_kilo_orchestrator()
        orchestrator.quota.set_policy(QuotaPolicy("kilo-primary", window="daily", limit_requests=1))
        orchestrator.quota.record_usage("kilo-primary", requests=1)

        outcome = orchestrator.route("Use fallback because primary exhausted", capability="code")
        self.assertTrue(outcome.success)
        self.assertEqual(outcome.selected_provider, "kilo-alt-1")

        # Exhaust remaining slots as well
        orchestrator.quota.set_policy(QuotaPolicy("kilo-alt-1", window="daily", limit_requests=0))
        orchestrator.quota.set_policy(QuotaPolicy("kilo-alt-2", window="daily", limit_requests=0))
        failed = orchestrator.route("No slots left", capability="code")
        self.assertFalse(failed.success)
        self.assertIsNone(failed.selected_provider)


if __name__ == "__main__":
    unittest.main()
