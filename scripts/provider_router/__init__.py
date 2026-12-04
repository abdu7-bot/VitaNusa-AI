"""Non-runtime Provider Router orchestration tools for VitaNusa-AI."""

from .adapters import (
    AgyProviderAdapter,
    CodexProviderAdapter,
    CopilotProviderAdapter,
    ManagedQuotaAdapter,
    QuotaUnavailableError,
    build_full_vitanusa_orchestrator,
)
from .circuit_breaker import (
    CircuitBreakerConfig,
    CircuitBreakerRegistry,
    CircuitSnapshot,
    VALID_CIRCUIT_STATES,
)
from .health import HealthCheckResult, ProviderHealthChecker, VALID_HEALTH_STATUSES
from .kilo import (
    KiloProviderAdapter,
    ProviderExecutionResult,
    ProviderOrchestrator,
    build_kilo_orchestrator,
)
from .quota import QuotaPolicy, QuotaSnapshot, QuotaTracker, VALID_QUOTA_WINDOWS, period_key_for
from .registry import ProviderRegistry, ProviderSpec, VALID_TIERS, default_vitanusa_registry
from .retry import (
    AttemptRecord,
    FallbackOutcome,
    PermanentProviderError,
    ProviderCallError,
    RetryPolicy,
    compute_backoff_delay,
    execute_with_fallback,
)

__all__ = [
    "AgyProviderAdapter",
    "AttemptRecord",
    "CircuitBreakerConfig",
    "CircuitBreakerRegistry",
    "CircuitSnapshot",
    "CodexProviderAdapter",
    "CopilotProviderAdapter",
    "FallbackOutcome",
    "HealthCheckResult",
    "KiloProviderAdapter",
    "ManagedQuotaAdapter",
    "PermanentProviderError",
    "ProviderCallError",
    "ProviderExecutionResult",
    "ProviderHealthChecker",
    "ProviderOrchestrator",
    "ProviderRegistry",
    "ProviderSpec",
    "QuotaPolicy",
    "QuotaSnapshot",
    "QuotaTracker",
    "QuotaUnavailableError",
    "RetryPolicy",
    "VALID_CIRCUIT_STATES",
    "VALID_HEALTH_STATUSES",
    "VALID_QUOTA_WINDOWS",
    "VALID_TIERS",
    "build_full_vitanusa_orchestrator",
    "build_kilo_orchestrator",
    "compute_backoff_delay",
    "default_vitanusa_registry",
    "execute_with_fallback",
    "period_key_for",
]
