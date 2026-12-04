"""Non-runtime circuit breaker registry for provider orchestration (T024)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from time import monotonic
from typing import Any

VALID_CIRCUIT_STATES = frozenset({"closed", "open", "half_open"})


def _default_utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class CircuitBreakerConfig:
    """Thresholds and recovery timing for provider circuit breakers."""

    failure_threshold: int = 3
    recovery_timeout_seconds: float = 30.0
    half_open_max_probes: int = 1
    success_threshold: int = 1

    def __post_init__(self) -> None:
        if isinstance(self.failure_threshold, bool) or self.failure_threshold < 1:
            raise ValueError("failure_threshold must be >= 1")
        if self.recovery_timeout_seconds <= 0:
            raise ValueError("recovery_timeout_seconds must be positive")
        if isinstance(self.half_open_max_probes, bool) or self.half_open_max_probes < 1:
            raise ValueError("half_open_max_probes must be >= 1")
        if isinstance(self.success_threshold, bool) or self.success_threshold < 1:
            raise ValueError("success_threshold must be >= 1")


@dataclass(frozen=True)
class CircuitSnapshot:
    """Immutable view of a provider's circuit breaker state."""

    provider_id: str
    state: str
    consecutive_failures: int
    consecutive_successes: int
    opened_at: str | None
    retry_after_seconds: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "state": self.state,
            "consecutive_failures": self.consecutive_failures,
            "consecutive_successes": self.consecutive_successes,
            "opened_at": self.opened_at,
            "retry_after_seconds": round(self.retry_after_seconds, 3),
        }


@dataclass
class _CircuitState:
    state: str = "closed"
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    opened_mono: float | None = None
    opened_at: str | None = None
    active_half_open_probes: int = 0


class CircuitBreakerRegistry:
    """Manages closed/open/half-open circuit states per provider_id."""

    def __init__(
        self,
        config: CircuitBreakerConfig | None = None,
        *,
        clock: Callable[[], float] = monotonic,
        wall_clock: Callable[[], datetime] = _default_utc_now,
    ) -> None:
        self.config = config or CircuitBreakerConfig()
        self._clock = clock
        self._wall_clock = wall_clock
        self._circuits: dict[str, _CircuitState] = {}

    def _entry(self, provider_id: str) -> _CircuitState:
        entry = self._circuits.get(provider_id)
        if entry is None:
            entry = _CircuitState()
            self._circuits[provider_id] = entry
        return entry

    def allow_request(self, provider_id: str) -> bool:
        entry = self._entry(provider_id)
        now = self._clock()

        if entry.state == "closed":
            return True

        if entry.state == "open":
            assert entry.opened_mono is not None
            if (now - entry.opened_mono) >= self.config.recovery_timeout_seconds:
                entry.state = "half_open"
                entry.consecutive_successes = 0
                entry.active_half_open_probes = 1
                return True
            return False

        # half_open
        if entry.active_half_open_probes < self.config.half_open_max_probes:
            entry.active_half_open_probes += 1
            return True
        return False

    def record_success(self, provider_id: str) -> CircuitSnapshot:
        entry = self._entry(provider_id)
        entry.consecutive_failures = 0
        if entry.state == "half_open":
            entry.active_half_open_probes = max(0, entry.active_half_open_probes - 1)
            entry.consecutive_successes += 1
            if entry.consecutive_successes >= self.config.success_threshold:
                entry.state = "closed"
                entry.consecutive_successes = 0
                entry.opened_mono = None
                entry.opened_at = None
        else:
            entry.state = "closed"
            entry.consecutive_successes += 1
            entry.opened_mono = None
            entry.opened_at = None
        return self.get_snapshot(provider_id)

    def record_failure(self, provider_id: str) -> CircuitSnapshot:
        entry = self._entry(provider_id)
        now_mono = self._clock()
        now_iso = self._wall_clock().astimezone(timezone.utc).isoformat()

        if entry.state == "half_open":
            entry.active_half_open_probes = 0
            entry.consecutive_successes = 0
            entry.consecutive_failures += 1
            entry.state = "open"
            entry.opened_mono = now_mono
            entry.opened_at = now_iso
            return self.get_snapshot(provider_id)

        entry.consecutive_successes = 0
        entry.consecutive_failures += 1
        if entry.consecutive_failures >= self.config.failure_threshold:
            entry.state = "open"
            entry.opened_mono = now_mono
            entry.opened_at = now_iso
        return self.get_snapshot(provider_id)

    def get_snapshot(self, provider_id: str) -> CircuitSnapshot:
        entry = self._entry(provider_id)
        retry_after = 0.0
        if entry.state == "open" and entry.opened_mono is not None:
            elapsed = max(0.0, self._clock() - entry.opened_mono)
            retry_after = max(0.0, self.config.recovery_timeout_seconds - elapsed)
        return CircuitSnapshot(
            provider_id=provider_id,
            state=entry.state,
            consecutive_failures=entry.consecutive_failures,
            consecutive_successes=entry.consecutive_successes,
            opened_at=entry.opened_at,
            retry_after_seconds=retry_after,
        )

    def reset(self, provider_id: str) -> None:
        if provider_id in self._circuits:
            del self._circuits[provider_id]

    def summary(self) -> dict[str, dict[str, Any]]:
        return {
            provider_id: self.get_snapshot(provider_id).to_dict()
            for provider_id in sorted(self._circuits.keys())
        }
