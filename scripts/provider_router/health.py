"""Non-runtime health checking for ProviderRegistry slots (T021)."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from time import perf_counter
from typing import Any

from .registry import ProviderRegistry, ProviderSpec

VALID_HEALTH_STATUSES = frozenset({"healthy", "degraded", "unhealthy", "unknown"})
ProbeCallable = Callable[[ProviderSpec], tuple[bool, str] | bool]


def _default_utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class HealthCheckResult:
    """Structured result of a single provider health probe."""

    provider_id: str
    status: str
    latency_ms: float
    checked_at: str
    error_code: str | None = None
    detail: str = ""
    probe_type: str = "callable"

    def __post_init__(self) -> None:
        if self.status not in VALID_HEALTH_STATUSES:
            raise ValueError(f"unsupported health status '{self.status}'")
        if self.latency_ms < 0:
            raise ValueError("latency_ms cannot be negative")

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "status": self.status,
            "latency_ms": round(self.latency_ms, 3),
            "checked_at": self.checked_at,
            "error_code": self.error_code,
            "detail": self.detail,
            "probe_type": self.probe_type,
        }


class ProviderHealthChecker:
    """Runs safe, bounded health checks for registered provider slots."""

    def __init__(
        self,
        registry: ProviderRegistry,
        *,
        degraded_threshold_ms: float = 1500.0,
        history_window: int = 20,
        clock: Callable[[], datetime] = _default_utc_now,
        timer: Callable[[], float] = perf_counter,
    ) -> None:
        if degraded_threshold_ms <= 0:
            raise ValueError("degraded_threshold_ms must be positive")
        if history_window <= 0:
            raise ValueError("history_window must be positive")

        self.registry = registry
        self.degraded_threshold_ms = float(degraded_threshold_ms)
        self.history_window = int(history_window)
        self._clock = clock
        self._timer = timer
        self._probes: dict[str, ProbeCallable] = {}
        self._history: dict[str, deque[HealthCheckResult]] = {}

    def register_probe(self, provider_id: str, probe: ProbeCallable) -> None:
        if not callable(probe):
            raise TypeError("probe must be callable")
        self._probes[provider_id] = probe

    def _record(self, result: HealthCheckResult) -> HealthCheckResult:
        bucket = self._history.get(result.provider_id)
        if bucket is None:
            bucket = deque(maxlen=self.history_window)
            self._history[result.provider_id] = bucket
        bucket.append(result)
        return result

    def check(self, provider_id: str) -> HealthCheckResult:
        checked_at = self._clock().astimezone(timezone.utc).isoformat()
        spec = self.registry.get(provider_id)
        if spec is None:
            return self._record(
                HealthCheckResult(
                    provider_id=provider_id,
                    status="unknown",
                    latency_ms=0.0,
                    checked_at=checked_at,
                    error_code="unregistered_provider",
                    detail="Provider belum terdaftar di registry.",
                )
            )

        if not spec.enabled:
            return self._record(
                HealthCheckResult(
                    provider_id=provider_id,
                    status="unhealthy",
                    latency_ms=0.0,
                    checked_at=checked_at,
                    error_code="provider_disabled",
                    detail="Provider sedang dinonaktifkan.",
                )
            )

        probe = self._probes.get(provider_id)
        if probe is None:
            return self._record(
                HealthCheckResult(
                    provider_id=provider_id,
                    status="unknown",
                    latency_ms=0.0,
                    checked_at=checked_at,
                    error_code="probe_not_configured",
                    detail="Health probe belum dikonfigurasi.",
                )
            )

        started = self._timer()
        try:
            raw_outcome = probe(spec)
        except Exception as exc:
            elapsed_ms = max(0.0, (self._timer() - started) * 1000.0)
            return self._record(
                HealthCheckResult(
                    provider_id=provider_id,
                    status="unhealthy",
                    latency_ms=elapsed_ms,
                    checked_at=checked_at,
                    error_code="probe_exception",
                    detail=f"Probe gagal dengan {type(exc).__name__}.",
                )
            )

        elapsed_ms = max(0.0, (self._timer() - started) * 1000.0)
        if isinstance(raw_outcome, tuple) and len(raw_outcome) == 2:
            ok, detail = bool(raw_outcome[0]), str(raw_outcome[1])
        else:
            ok, detail = bool(raw_outcome), ""

        if not ok:
            return self._record(
                HealthCheckResult(
                    provider_id=provider_id,
                    status="unhealthy",
                    latency_ms=elapsed_ms,
                    checked_at=checked_at,
                    error_code="probe_failed",
                    detail=detail or "Probe mengembalikan status gagal.",
                )
            )

        if elapsed_ms > self.degraded_threshold_ms:
            return self._record(
                HealthCheckResult(
                    provider_id=provider_id,
                    status="degraded",
                    latency_ms=elapsed_ms,
                    checked_at=checked_at,
                    error_code="high_latency",
                    detail=detail or "Latensi probe melewati ambang batas.",
                )
            )

        return self._record(
            HealthCheckResult(
                provider_id=provider_id,
                status="healthy",
                latency_ms=elapsed_ms,
                checked_at=checked_at,
                detail=detail or "ok",
            )
        )

    def check_all(self, *, enabled_only: bool = True) -> dict[str, HealthCheckResult]:
        results: dict[str, HealthCheckResult] = {}
        for spec in self.registry.list_providers(enabled_only=enabled_only):
            results[spec.provider_id] = self.check(spec.provider_id)
        return results

    def last_result(self, provider_id: str) -> HealthCheckResult | None:
        bucket = self._history.get(provider_id)
        if not bucket:
            return None
        return bucket[-1]

    def error_rate(self, provider_id: str) -> float:
        bucket = self._history.get(provider_id)
        if not bucket:
            return 0.0
        unhealthy_count = sum(1 for item in bucket if item.status == "unhealthy")
        return unhealthy_count / len(bucket)

    def is_available(self, provider_id: str) -> bool:
        latest = self.last_result(provider_id)
        if latest is None:
            return False
        return latest.status in {"healthy", "degraded"}

    def summary(self) -> dict[str, Any]:
        return {
            provider_id: {
                "last": bucket[-1].to_dict(),
                "error_rate": round(self.error_rate(provider_id), 4),
                "samples": len(bucket),
                "available": self.is_available(provider_id),
            }
            for provider_id, bucket in sorted(self._history.items())
            if bucket
        }
