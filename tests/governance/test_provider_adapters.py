from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.provider_router.adapters import (  # noqa: E402
    AgyProviderAdapter,
    CodexProviderAdapter,
    CopilotProviderAdapter,
    QuotaUnavailableError,
    build_full_vitanusa_orchestrator,
)
from scripts.provider_router.kilo import ProviderExecutionResult  # noqa: E402
from scripts.provider_router.quota import QuotaPolicy, QuotaTracker  # noqa: E402
from scripts.provider_router.registry import ProviderSpec  # noqa: E402
from scripts.provider_router.retry import PermanentProviderError, RetryPolicy  # noqa: E402


class ProviderAdaptersTests(unittest.TestCase):
    def test_adapters_fail_closed_when_quota_missing_or_exhausted(self) -> None:
        empty_tracker = QuotaTracker(require_explicit_policy=True)
        copilot = CopilotProviderAdapter(
            ProviderSpec("copilot-1", "copilot", "daily_free", 30),
            quota_tracker=empty_tracker,
        )
        codex = CodexProviderAdapter(
            ProviderSpec("codex-1", "codex", "monthly_free", 40),
            quota_tracker=empty_tracker,
        )
        agy = AgyProviderAdapter(
            ProviderSpec("agy-1", "agy", "monthly_free", 50),
            quota_tracker=empty_tracker,
        )

        for adapter in (copilot, codex, agy):
            with self.subTest(provider=adapter.spec.provider_id):
                with self.assertRaises(QuotaUnavailableError):
                    adapter.execute("check fail-closed", dry_run=True)

        # Configure quota of 1, consume it, then verify exhaustion raises QuotaUnavailableError
        empty_tracker.set_policy(QuotaPolicy("copilot-1", window="daily", limit_requests=1))
        empty_tracker.record_usage("copilot-1", requests=1)
        with self.assertRaises(QuotaUnavailableError):
            copilot.execute("exhausted", dry_run=True)

    def test_full_fallback_chain_kilo_to_copilot_to_codex_to_agy_and_all_exhausted(self) -> None:
        def ok_runner(spec: ProviderSpec, _prompt: str, _cap: str) -> ProviderExecutionResult:
            return ProviderExecutionResult(spec.provider_id, spec.family, "ok", f"from-{spec.provider_id}", tokens_used=10, dry_run=False)

        def failing_kilo(_spec: ProviderSpec, _prompt: str, _cap: str) -> ProviderExecutionResult:
            raise PermanentProviderError("kilo_down")

        def depleted_copilot(spec: ProviderSpec, _prompt: str, _cap: str) -> ProviderExecutionResult:
            raise QuotaUnavailableError(spec.provider_id)

        orchestrator = build_full_vitanusa_orchestrator(
            runners={
                "kilo-primary": failing_kilo,
                "kilo-alt-1": failing_kilo,
                "copilot-1": depleted_copilot,
                "codex-1": ok_runner,
                "agy-1": ok_runner,
            },
            retry_policy=RetryPolicy(max_attempts=1, base_delay_seconds=0.0, max_delay_seconds=0.0),
        )

        # Kilo fails & Copilot signals quota unavailable -> Codex succeeds
        out1 = orchestrator.route("Build module", capability="code", dry_run=False)
        self.assertTrue(out1.success)
        self.assertEqual(out1.selected_provider, "codex-1")

        # Exhaust Codex quota -> Agy succeeds
        orchestrator.quota.set_policy(QuotaPolicy("codex-1", window="monthly", limit_requests=1))
        orchestrator.quota.record_usage("codex-1", requests=1)
        out2 = orchestrator.route("Review module", capability="code", dry_run=False)
        self.assertTrue(out2.success)
        self.assertEqual(out2.selected_provider, "agy-1")

        # Exhaust Agy as well -> controlled failure
        orchestrator.quota.set_policy(QuotaPolicy("agy-1", window="monthly", limit_requests=1))
        orchestrator.quota.record_usage("agy-1", requests=1)
        out3 = orchestrator.route("No quota left", capability="code", dry_run=False)
        self.assertFalse(out3.success)
        self.assertIsNone(out3.selected_provider)

    def test_cli_status_json_smoke(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "scripts.provider_router.adapters", "--status", "--json"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        ids = [item["provider_id"] for item in payload["providers"]]
        self.assertEqual(ids, ["kilo-primary", "kilo-alt-1", "copilot-1", "codex-1", "agy-1"])
        self.assertIn("quota", payload)


if __name__ == "__main__":
    unittest.main()
