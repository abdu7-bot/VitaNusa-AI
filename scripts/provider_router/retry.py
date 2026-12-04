"""Non-runtime retry with exponential backoff and ordered provider fallback (T023)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import random
import time
from typing import Any


class ProviderCallError(RuntimeError):
    """Structured provider execution error with retryability flag."""

    def __init__(self, error_code: str, message: str = "", *, retryable: bool = True) -> None:
        super().__init__(message or error_code)
        cleaned_code = str(error_code).strip() or "provider_error"
        self.error_code = cleaned_code
        self.retryable = bool(retryable)


class PermanentProviderError(ProviderCallError):
    """Non-retryable provider error that immediately fails over to the next slot."""

    def __init__(self, error_code: str, message: str = "") -> None:
        super().__init__(error_code, message, retryable=False)


@dataclass(frozen=True)
class RetryPolicy:
    """Exponential backoff policy for transient provider errors."""

    max_attempts: int = 3
    base_delay_seconds: float = 0.25
    max_delay_seconds: float = 5.0
    backoff_multiplier: float = 2.0
    jitter_ratio: float = 0.0

    def __post_init__(self) -> None:
        if isinstance(self.max_attempts, bool) or self.max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        if self.base_delay_seconds < 0:
            raise ValueError("base_delay_seconds cannot be negative")
        if self.max_delay_seconds < self.base_delay_seconds:
            raise ValueError("max_delay_seconds must be >= base_delay_seconds")
        if self.backoff_multiplier < 1.0:
            raise ValueError("backoff_multiplier must be >= 1.0")
        if not (0.0 <= self.jitter_ratio <= 1.0):
            raise ValueError("jitter_ratio must be in [0.0, 1.0]")


def compute_backoff_delay(
    policy: RetryPolicy,
    retry_number: int,
    *,
    rng: random.Random | None = None,
) -> float:
    """Compute delay in seconds before retry attempt (1-based retry index)."""

    if retry_number < 1:
        raise ValueError("retry_number must be >= 1")
    raw_delay = policy.base_delay_seconds * (policy.backoff_multiplier ** (retry_number - 1))
    capped = min(policy.max_delay_seconds, raw_delay)
    if policy.jitter_ratio > 0.0 and capped > 0.0:
        generator = rng or random
        span = capped * policy.jitter_ratio
        capped = max(0.0, min(policy.max_delay_seconds, capped + generator.uniform(-span, span)))
    return float(capped)


@dataclass(frozen=True)
class AttemptRecord:
    """Audit record of a single provider attempt or guard skip."""

    provider_id: str
    attempt: int
    success: bool
    error_code: str | None = None
    delay_before_seconds: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "attempt": self.attempt,
            "success": self.success,
            "error_code": self.error_code,
            "delay_before_seconds": round(self.delay_before_seconds, 6),
        }


@dataclass(frozen=True)
class FallbackOutcome:
    """Result returned by ordered fallback execution across provider candidates."""

    success: bool
    selected_provider: str | None
    result: Any
    attempts: tuple[AttemptRecord, ...]
    exhausted_providers: tuple[str, ...]
    error_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "selected_provider": self.selected_provider,
            "attempts": [item.to_dict() for item in self.attempts],
            "exhausted_providers": list(self.exhausted_providers),
            "error_code": self.error_code,
        }


def execute_with_fallback(
    provider_ids: Sequence[str],
    call_fn: Callable[[str], Any],
    *,
    retry_policy: RetryPolicy = RetryPolicy(),
    sleeper: Callable[[float], None] = time.sleep,
    rng: random.Random | None = None,
    can_try: Callable[[str], bool] | None = None,
    on_success: Callable[[str, Any], None] | None = None,
    on_failure: Callable[[str, str, bool], None] | None = None,
) -> FallbackOutcome:
    """Execute `call_fn` across ordered `provider_ids` with retry and backoff."""

    attempts: list[AttemptRecord] = []
    exhausted: list[str] = []
    last_error_code: str | None = None

    for provider_id in provider_ids:
        if can_try is not None and not can_try(provider_id):
            attempts.append(
                AttemptRecord(
                    provider_id=provider_id,
                    attempt=0,
                    success=False,
                    error_code="skipped_by_guard",
                    delay_before_seconds=0.0,
                )
            )
            exhausted.append(provider_id)
            last_error_code = last_error_code or "skipped_by_guard"
            continue

        for attempt_idx in range(1, retry_policy.max_attempts + 1):
            delay = 0.0
            if attempt_idx > 1:
                delay = compute_backoff_delay(retry_policy, attempt_idx - 1, rng=rng)
                if delay > 0.0:
                    sleeper(delay)

            try:
                value = call_fn(provider_id)
            except ProviderCallError as exc:
                last_error_code = exc.error_code
                attempts.append(
                    AttemptRecord(
                        provider_id=provider_id,
                        attempt=attempt_idx,
                        success=False,
                        error_code=exc.error_code,
                        delay_before_seconds=delay,
                    )
                )
                if on_failure is not None:
                    on_failure(provider_id, exc.error_code, exc.retryable)
                if not exc.retryable:
                    exhausted.append(provider_id)
                    break
                if attempt_idx == retry_policy.max_attempts:
                    exhausted.append(provider_id)
            except Exception as exc:
                safe_code = f"unexpected_{type(exc).__name__.lower()}"
                last_error_code = safe_code
                attempts.append(
                    AttemptRecord(
                        provider_id=provider_id,
                        attempt=attempt_idx,
                        success=False,
                        error_code=safe_code,
                        delay_before_seconds=delay,
                    )
                )
                if on_failure is not None:
                    on_failure(provider_id, safe_code, True)
                if attempt_idx == retry_policy.max_attempts:
                    exhausted.append(provider_id)
            else:
                attempts.append(
                    AttemptRecord(
                        provider_id=provider_id,
                        attempt=attempt_idx,
                        success=True,
                        error_code=None,
                        delay_before_seconds=delay,
                    )
                )
                if on_success is not None:
                    on_success(provider_id, value)
                return FallbackOutcome(
                    success=True,
                    selected_provider=provider_id,
                    result=value,
                    attempts=tuple(attempts),
                    exhausted_providers=tuple(exhausted),
                    error_code=None,
                )

    return FallbackOutcome(
        success=False,
        selected_provider=None,
        result=None,
        attempts=tuple(attempts),
        exhausted_providers=tuple(exhausted),
        error_code=last_error_code or "no_providers_available",
    )
