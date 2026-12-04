"""Non-runtime quota tracking with explicit limits and atomic persistence (T022)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Any

VALID_QUOTA_WINDOWS = frozenset({"hourly", "daily", "monthly", "total"})


def _default_utc_now() -> datetime:
    return datetime.now(timezone.utc)


def period_key_for(window: str, now: datetime) -> str:
    """Compute the deterministic UTC bucket key for a quota window."""

    if window not in VALID_QUOTA_WINDOWS:
        raise ValueError(f"unsupported quota window '{window}'")
    utc_now = now.astimezone(timezone.utc)
    if window == "hourly":
        return utc_now.strftime("%Y-%m-%dT%H")
    if window == "daily":
        return utc_now.strftime("%Y-%m-%d")
    if window == "monthly":
        return utc_now.strftime("%Y-%m")
    return "total"


@dataclass(frozen=True)
class QuotaPolicy:
    """Explicit request/token quota policy for a provider slot."""

    provider_id: str
    window: str = "daily"
    limit_requests: int | None = None
    limit_tokens: int | None = None
    warn_ratio: float = 0.8

    def __post_init__(self) -> None:
        pid = str(self.provider_id).strip()
        if not pid:
            raise ValueError("provider_id cannot be empty")
        object.__setattr__(self, "provider_id", pid)

        win = str(self.window).strip().lower()
        if win not in VALID_QUOTA_WINDOWS:
            raise ValueError(f"unsupported window '{self.window}'")
        object.__setattr__(self, "window", win)

        if self.limit_requests is None and self.limit_tokens is None:
            raise ValueError("at least one of limit_requests or limit_tokens must be configured")

        if self.limit_requests is not None and (isinstance(self.limit_requests, bool) or self.limit_requests < 0):
            raise ValueError("limit_requests must be a non-negative integer")
        if self.limit_tokens is not None and (isinstance(self.limit_tokens, bool) or self.limit_tokens < 0):
            raise ValueError("limit_tokens must be a non-negative integer")

        if isinstance(self.warn_ratio, bool) or not (0.0 < float(self.warn_ratio) <= 1.0):
            raise ValueError("warn_ratio must be in (0.0, 1.0]")
        object.__setattr__(self, "warn_ratio", float(self.warn_ratio))

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "window": self.window,
            "limit_requests": self.limit_requests,
            "limit_tokens": self.limit_tokens,
            "warn_ratio": self.warn_ratio,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QuotaPolicy":
        return cls(
            provider_id=data["provider_id"],
            window=data.get("window", "daily"),
            limit_requests=data.get("limit_requests"),
            limit_tokens=data.get("limit_tokens"),
            warn_ratio=data.get("warn_ratio", 0.8),
        )


@dataclass(frozen=True)
class QuotaSnapshot:
    """Immutable view of current quota consumption and remaining budget."""

    provider_id: str
    window: str
    period_key: str
    used_requests: int
    used_tokens: int
    limit_requests: int | None
    limit_tokens: int | None
    remaining_requests: int | None
    remaining_tokens: int | None
    exhausted: bool
    warning: bool
    updated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "window": self.window,
            "period_key": self.period_key,
            "used_requests": self.used_requests,
            "used_tokens": self.used_tokens,
            "limit_requests": self.limit_requests,
            "limit_tokens": self.limit_tokens,
            "remaining_requests": self.remaining_requests,
            "remaining_tokens": self.remaining_tokens,
            "exhausted": self.exhausted,
            "warning": self.warning,
            "updated_at": self.updated_at,
        }


class QuotaTracker:
    """Tracks per-provider request/token usage with rollover and atomic state writes."""

    def __init__(
        self,
        *,
        state_path: Path | str | None = None,
        require_explicit_policy: bool = True,
        clock: Callable[[], datetime] = _default_utc_now,
    ) -> None:
        self._state_path = Path(state_path) if state_path is not None else None
        self._require_explicit_policy = bool(require_explicit_policy)
        self._clock = clock
        self._policies: dict[str, QuotaPolicy] = {}
        self._usage: dict[str, dict[str, Any]] = {}
        if self._state_path is not None and self._state_path.exists():
            self._load_state()

    def _load_state(self) -> None:
        assert self._state_path is not None
        raw = json.loads(self._state_path.read_text(encoding="utf-8"))
        for pid, pol_data in raw.get("policies", {}).items():
            self._policies[pid] = QuotaPolicy.from_dict(pol_data)
        for pid, usage_data in raw.get("usage", {}).items():
            self._usage[pid] = {
                "period_key": str(usage_data["period_key"]),
                "used_requests": int(usage_data["used_requests"]),
                "used_tokens": int(usage_data["used_tokens"]),
                "updated_at": str(usage_data["updated_at"]),
            }

    def _save_state(self) -> None:
        if self._state_path is None:
            return
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "policies": {pid: pol.to_dict() for pid, pol in sorted(self._policies.items())},
            "usage": {pid: dict(entry) for pid, entry in sorted(self._usage.items())},
        }
        fd, tmp_name = tempfile.mkstemp(
            prefix=".quota-",
            suffix=".tmp",
            dir=str(self._state_path.parent),
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self._state_path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)

    def _now(self) -> datetime:
        return self._clock().astimezone(timezone.utc)

    def _ensure_bucket(self, provider_id: str, window: str, now: datetime) -> dict[str, Any]:
        expected_key = period_key_for(window, now)
        bucket = self._usage.get(provider_id)
        if bucket is None or bucket["period_key"] != expected_key:
            bucket = {
                "period_key": expected_key,
                "used_requests": 0,
                "used_tokens": 0,
                "updated_at": now.isoformat(),
            }
            self._usage[provider_id] = bucket
        return bucket

    def set_policy(self, policy: QuotaPolicy) -> None:
        if not isinstance(policy, QuotaPolicy):
            raise TypeError("policy must be a QuotaPolicy instance")
        self._policies[policy.provider_id] = policy
        self._save_state()

    @staticmethod
    def _validate_delta(requests: int, tokens: int) -> None:
        if isinstance(requests, bool) or not isinstance(requests, int) or requests < 0:
            raise ValueError("requests must be a non-negative integer")
        if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens < 0:
            raise ValueError("tokens must be a non-negative integer")

    def can_consume(self, provider_id: str, *, requests: int = 1, tokens: int = 0) -> bool:
        self._validate_delta(requests, tokens)
        policy = self._policies.get(provider_id)
        if policy is None:
            return not self._require_explicit_policy

        bucket = self._ensure_bucket(provider_id, policy.window, self._now())
        if policy.limit_requests is not None and bucket["used_requests"] + requests > policy.limit_requests:
            return False
        if policy.limit_tokens is not None and bucket["used_tokens"] + tokens > policy.limit_tokens:
            return False
        return True

    def record_usage(self, provider_id: str, *, requests: int = 1, tokens: int = 0) -> QuotaSnapshot:
        self._validate_delta(requests, tokens)
        policy = self._policies.get(provider_id)
        if policy is None and self._require_explicit_policy:
            raise KeyError(f"no explicit quota policy configured for '{provider_id}'")

        window = policy.window if policy is not None else "daily"
        now = self._now()
        bucket = self._ensure_bucket(provider_id, window, now)
        bucket["used_requests"] += requests
        bucket["used_tokens"] += tokens
        bucket["updated_at"] = now.isoformat()
        self._save_state()
        return self.get_snapshot(provider_id)

    def get_snapshot(self, provider_id: str) -> QuotaSnapshot:
        policy = self._policies.get(provider_id)
        if policy is None and self._require_explicit_policy:
            raise KeyError(f"no explicit quota policy configured for '{provider_id}'")

        window = policy.window if policy is not None else "daily"
        now = self._now()
        bucket = self._ensure_bucket(provider_id, window, now)
        used_req = int(bucket["used_requests"])
        used_tok = int(bucket["used_tokens"])

        lim_req = policy.limit_requests if policy is not None else None
        lim_tok = policy.limit_tokens if policy is not None else None
        rem_req = max(0, lim_req - used_req) if lim_req is not None else None
        rem_tok = max(0, lim_tok - used_tok) if lim_tok is not None else None

        req_exhausted = lim_req is not None and used_req >= lim_req
        tok_exhausted = lim_tok is not None and used_tok >= lim_tok
        exhausted = req_exhausted or tok_exhausted

        warn_ratio = policy.warn_ratio if policy is not None else 0.8
        req_warn = lim_req is not None and (lim_req == 0 or (used_req / lim_req) >= warn_ratio)
        tok_warn = lim_tok is not None and (lim_tok == 0 or (used_tok / lim_tok) >= warn_ratio)

        return QuotaSnapshot(
            provider_id=provider_id,
            window=window,
            period_key=bucket["period_key"],
            used_requests=used_req,
            used_tokens=used_tok,
            limit_requests=lim_req,
            limit_tokens=lim_tok,
            remaining_requests=rem_req,
            remaining_tokens=rem_tok,
            exhausted=exhausted,
            warning=req_warn or tok_warn,
            updated_at=bucket["updated_at"],
        )

    def reset(self, provider_id: str) -> None:
        if provider_id in self._usage:
            del self._usage[provider_id]
            self._save_state()

    def summary(self) -> dict[str, dict[str, Any]]:
        provider_ids = sorted(set(self._policies.keys()) | set(self._usage.keys()))
        return {pid: self.get_snapshot(pid).to_dict() for pid in provider_ids}
