"""Quota-guarded adapters for Copilot, Codex, and Agy plus full P2 orchestrator (T026)."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping
from datetime import datetime
import json
from typing import Any

from .circuit_breaker import CircuitBreakerConfig, CircuitBreakerRegistry
from .health import ProviderHealthChecker
from .kilo import (
    KiloProviderAdapter,
    ProviderExecutionResult,
    ProviderOrchestrator,
    RunnerCallable,
)
from .quota import QuotaPolicy, QuotaTracker
from .registry import ProviderRegistry, ProviderSpec
from .retry import PermanentProviderError, ProviderCallError, RetryPolicy


class QuotaUnavailableError(PermanentProviderError):
    """Raised when a provider lacks explicit quota or its quota is depleted."""

    def __init__(self, provider_id: str, message: str = "") -> None:
        super().__init__(
            "quota_unavailable",
            message or f"Quota unavailable for provider '{provider_id}'",
        )


class ManagedQuotaAdapter:
    """Base adapter that strictly enforces explicit quota before any execution."""

    family: str = ""
    expected_tier: str | None = None

    def __init__(
        self,
        spec: ProviderSpec,
        *,
        quota_tracker: QuotaTracker,
        runner: RunnerCallable | None = None,
    ) -> None:
        if self.family and spec.family != self.family:
            raise ValueError(f"{type(self).__name__} requires family='{self.family}', got '{spec.family}'")
        if self.expected_tier and spec.tier != self.expected_tier:
            raise ValueError(
                f"{type(self).__name__} requires tier='{self.expected_tier}', got '{spec.tier}'"
            )
        if spec.assumed_free_unlimited:
            raise ValueError("free unlimited quota assumptions are prohibited")
        self.spec = spec
        self.quota_tracker = quota_tracker
        self._runner = runner

    def execute(
        self,
        prompt: str,
        *,
        capability: str = "code",
        dry_run: bool = True,
        estimated_tokens: int = 0,
    ) -> ProviderExecutionResult:
        if capability not in self.spec.capabilities:
            raise ProviderCallError(
                "unsupported_capability",
                f"{self.spec.provider_id} does not support '{capability}'",
                retryable=False,
            )
        if not self.quota_tracker.can_consume(
            self.spec.provider_id,
            requests=1,
            tokens=max(0, estimated_tokens),
        ):
            raise QuotaUnavailableError(self.spec.provider_id)

        if self._runner is not None:
            result = self._runner(self.spec, prompt, capability)
            if not isinstance(result, ProviderExecutionResult):
                raise ProviderCallError("invalid_adapter_result", retryable=False)
            return result

        if not dry_run:
            raise ProviderCallError(
                "live_runner_not_configured",
                f"No live runner configured for {self.spec.provider_id}",
                retryable=False,
            )

        return ProviderExecutionResult(
            provider_id=self.spec.provider_id,
            family=self.spec.family,
            status="dry_run",
            output=f"[dry-run:{self.spec.provider_id}/{capability}] {prompt[:80]}",
            tokens_used=0,
            dry_run=True,
        )


class CopilotProviderAdapter(ManagedQuotaAdapter):
    """Quota-guarded adapter for daily-free Copilot slots."""

    family = "copilot"
    expected_tier = "daily_free"


class CodexProviderAdapter(ManagedQuotaAdapter):
    """Quota-guarded adapter for monthly-free Codex slots."""

    family = "codex"
    expected_tier = "monthly_free"


class AgyProviderAdapter(ManagedQuotaAdapter):
    """Quota-guarded adapter for monthly-free Agy slots."""

    family = "agy"
    expected_tier = "monthly_free"


def build_full_vitanusa_orchestrator(
    *,
    runners: Mapping[str, RunnerCallable] | None = None,
    quota_state_path: str | None = None,
    retry_policy: RetryPolicy | None = None,
    clock: Callable[[], datetime] | None = None,
) -> ProviderOrchestrator:
    """Build full P2 orchestrator: Kilo primary/alt -> Copilot -> Codex -> Agy."""

    registry = ProviderRegistry(
        [
            ProviderSpec(
                provider_id="kilo-primary",
                family="kilo",
                tier="auto_free",
                priority=10,
                capabilities=("plan", "code", "review"),
                policy_tags=("primary", "audit_required"),
            ),
            ProviderSpec(
                provider_id="kilo-alt-1",
                family="kilo",
                tier="auto_free",
                priority=20,
                capabilities=("code", "review"),
                policy_tags=("fallback", "audit_required"),
            ),
            ProviderSpec(
                provider_id="copilot-1",
                family="copilot",
                tier="daily_free",
                priority=30,
                capabilities=("code", "review"),
                policy_tags=("daily_quota_tracked",),
            ),
            ProviderSpec(
                provider_id="codex-1",
                family="codex",
                tier="monthly_free",
                priority=40,
                capabilities=("plan", "code"),
                policy_tags=("monthly_quota_tracked",),
            ),
            ProviderSpec(
                provider_id="agy-1",
                family="agy",
                tier="monthly_free",
                priority=50,
                capabilities=("plan", "code", "review"),
                policy_tags=("monthly_quota_tracked",),
            ),
        ]
    )

    health = ProviderHealthChecker(registry)
    quota = QuotaTracker(state_path=quota_state_path, **({"clock": clock} if clock else {}))
    circuit_breaker = CircuitBreakerRegistry(CircuitBreakerConfig(failure_threshold=2))

    default_quotas = (
        QuotaPolicy("kilo-primary", window="daily", limit_requests=100),
        QuotaPolicy("kilo-alt-1", window="daily", limit_requests=100),
        QuotaPolicy("copilot-1", window="daily", limit_requests=50),
        QuotaPolicy("codex-1", window="monthly", limit_requests=200),
        QuotaPolicy("agy-1", window="monthly", limit_requests=200),
    )
    for policy in default_quotas:
        quota.set_policy(policy)
        health.register_probe(policy.provider_id, lambda spec: (spec.enabled, "configured"))

    orchestrator = ProviderOrchestrator(
        registry=registry,
        health=health,
        quota=quota,
        circuit_breaker=circuit_breaker,
        retry_policy=retry_policy or RetryPolicy(max_attempts=2, base_delay_seconds=0.0, max_delay_seconds=0.0),
    )

    runner_map = dict(runners or {})
    adapter_classes: dict[str, type[ManagedQuotaAdapter]] = {
        "copilot": CopilotProviderAdapter,
        "codex": CodexProviderAdapter,
        "agy": AgyProviderAdapter,
    }
    for spec in registry.list_providers():
        runner = runner_map.get(spec.provider_id)
        if spec.family == "kilo":
            orchestrator.register_adapter(KiloProviderAdapter(spec, runner=runner))
        else:
            cls = adapter_classes[spec.family]
            orchestrator.register_adapter(cls(spec, quota_tracker=quota, runner=runner))

    return orchestrator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect VitaNusa full P2 provider orchestrator.")
    parser.add_argument("--status", action="store_true", help="Print status snapshot.")
    parser.add_argument("--json", action="store_true", help="Output JSON format.")
    args = parser.parse_args(argv)

    orchestrator = build_full_vitanusa_orchestrator()
    snapshot = orchestrator.status_snapshot()
    if args.json:
        print(json.dumps(snapshot, indent=2))
        return 0

    for item in snapshot["providers"]:
        pid = item["provider_id"]
        q = snapshot["quota"].get(pid, {})
        print(f"{item['priority']:02d} {pid} [{item['family']}/{item['tier']}] remaining={q.get('remaining_requests')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
