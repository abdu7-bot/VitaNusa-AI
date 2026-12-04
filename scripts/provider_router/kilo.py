"""Non-runtime Kilo provider integration and unified orchestrator (T025)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .circuit_breaker import CircuitBreakerConfig, CircuitBreakerRegistry
from .health import ProviderHealthChecker
from .quota import QuotaPolicy, QuotaTracker
from .registry import ProviderRegistry, ProviderSpec
from .retry import FallbackOutcome, ProviderCallError, RetryPolicy, execute_with_fallback


@dataclass(frozen=True)
class ProviderExecutionResult:
    """Structured output returned by an orchestration provider adapter."""

    provider_id: str
    family: str
    status: str
    output: str
    tokens_used: int = 0
    dry_run: bool = True
    error_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "family": self.family,
            "status": self.status,
            "output": self.output,
            "tokens_used": self.tokens_used,
            "dry_run": self.dry_run,
            "error_code": self.error_code,
        }


RunnerCallable = Callable[[ProviderSpec, str, str], ProviderExecutionResult]


class KiloProviderAdapter:
    """Adapter for Kilo primary and fallback slots (`kilo-primary`, `kilo-alt-*`)."""

    family = "kilo"

    def __init__(
        self,
        spec: ProviderSpec,
        *,
        runner: RunnerCallable | None = None,
    ) -> None:
        if spec.family != self.family:
            raise ValueError(f"KiloProviderAdapter requires family='kilo', got '{spec.family}'")
        self.spec = spec
        self._runner = runner

    def execute(
        self,
        prompt: str,
        *,
        capability: str = "code",
        dry_run: bool = True,
    ) -> ProviderExecutionResult:
        if capability not in self.spec.capabilities:
            raise ProviderCallError(
                "unsupported_capability",
                f"{self.spec.provider_id} does not support '{capability}'",
                retryable=False,
            )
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
            family=self.family,
            status="dry_run",
            output=f"[dry-run:{self.spec.provider_id}/{capability}] {prompt[:80]}",
            tokens_used=0,
            dry_run=True,
        )


class ProviderOrchestrator:
    """Coordinates registry, health, quota, circuit breaker, retry, and adapters."""

    def __init__(
        self,
        *,
        registry: ProviderRegistry,
        health: ProviderHealthChecker,
        quota: QuotaTracker,
        circuit_breaker: CircuitBreakerRegistry,
        retry_policy: RetryPolicy = RetryPolicy(max_attempts=2, base_delay_seconds=0.0, max_delay_seconds=0.0),
        sleeper: Callable[[float], None] = lambda _sec: None,
    ) -> None:
        self.registry = registry
        self.health = health
        self.quota = quota
        self.circuit_breaker = circuit_breaker
        self.retry_policy = retry_policy
        self._sleeper = sleeper
        self._adapters: dict[str, Any] = {}

    def register_adapter(self, adapter: Any) -> None:
        self._adapters[adapter.spec.provider_id] = adapter

    def get_adapter(self, provider_id: str) -> Any | None:
        return self._adapters.get(provider_id)

    def _can_try(self, provider_id: str, *, estimated_tokens: int) -> bool:
        if provider_id not in self._adapters:
            return False
        if not self.quota.can_consume(provider_id, requests=1, tokens=estimated_tokens):
            return False
        last_health = self.health.last_result(provider_id)
        if last_health is not None and not self.health.is_available(provider_id):
            return False
        return self.circuit_breaker.allow_request(provider_id)

    def route(
        self,
        task_prompt: str,
        *,
        capability: str = "code",
        estimated_tokens: int = 0,
        dry_run: bool = True,
        families: Sequence[str] | None = None,
    ) -> FallbackOutcome:
        allowed_families = {fam.strip().lower() for fam in families} if families else None
        candidates = [
            spec.provider_id
            for spec in self.registry.list_providers(enabled_only=True, capability=capability)
            if allowed_families is None or spec.family in allowed_families
        ]

        def call_fn(provider_id: str) -> ProviderExecutionResult:
            adapter = self._adapters[provider_id]
            return adapter.execute(task_prompt, capability=capability, dry_run=dry_run)

        def on_success(provider_id: str, result: ProviderExecutionResult) -> None:
            self.circuit_breaker.record_success(provider_id)
            used_tokens = max(estimated_tokens, int(result.tokens_used))
            self.quota.record_usage(provider_id, requests=1, tokens=used_tokens)

        def on_failure(provider_id: str, _error_code: str, _retryable: bool) -> None:
            self.circuit_breaker.record_failure(provider_id)

        return execute_with_fallback(
            candidates,
            call_fn,
            retry_policy=self.retry_policy,
            sleeper=self._sleeper,
            can_try=lambda pid: self._can_try(pid, estimated_tokens=estimated_tokens),
            on_success=on_success,
            on_failure=on_failure,
        )

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "providers": self.registry.to_dict()["providers"],
            "health": self.health.summary(),
            "quota": self.quota.summary(),
            "circuit_breaker": self.circuit_breaker.summary(),
        }


def build_kilo_orchestrator(
    *,
    runners: Mapping[str, RunnerCallable] | None = None,
    quota_state_path: str | None = None,
    retry_policy: RetryPolicy | None = None,
    clock: Callable[[], datetime] | None = None,
) -> ProviderOrchestrator:
    """Build an orchestrator with Kilo primary and fallback slots configured."""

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
                provider_id="kilo-alt-2",
                family="kilo",
                tier="auto_free",
                priority=25,
                capabilities=("code",),
                policy_tags=("fallback",),
            ),
        ]
    )
    health = ProviderHealthChecker(registry)
    quota = QuotaTracker(state_path=quota_state_path, **({"clock": clock} if clock else {}))
    circuit_breaker = CircuitBreakerRegistry(CircuitBreakerConfig(failure_threshold=2))

    for pid, limit in (("kilo-primary", 100), ("kilo-alt-1", 100), ("kilo-alt-2", 100)):
        quota.set_policy(QuotaPolicy(pid, window="daily", limit_requests=limit))
        health.register_probe(pid, lambda spec: (spec.enabled, "configured"))

    orchestrator = ProviderOrchestrator(
        registry=registry,
        health=health,
        quota=quota,
        circuit_breaker=circuit_breaker,
        retry_policy=retry_policy or RetryPolicy(max_attempts=2, base_delay_seconds=0.0, max_delay_seconds=0.0),
    )
    runner_map = dict(runners or {})
    for spec in registry.list_providers():
        orchestrator.register_adapter(KiloProviderAdapter(spec, runner=runner_map.get(spec.provider_id)))
    return orchestrator
