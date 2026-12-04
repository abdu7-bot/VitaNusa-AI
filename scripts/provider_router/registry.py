"""Non-runtime provider registry for autonomous agent orchestration (T020)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import re
from typing import Any

VALID_TIERS = frozenset({"auto_free", "daily_free", "monthly_free", "paid", "local"})
PROVIDER_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SECRET_METADATA_PATTERN = re.compile(
    r"(api[_-]?key|token|secret|password|credential|private[_-]?key)",
    re.IGNORECASE,
)


def _normalize_string_tuple(values: tuple[str, ...] | list[str] | set[str], field_name: str) -> tuple[str, ...]:
    if not isinstance(values, (tuple, list, set)):
        raise ValueError(f"{field_name} must be a sequence of strings")
    cleaned: list[str] = []
    for item in values:
        text = str(item).strip().lower()
        if not text:
            raise ValueError(f"{field_name} contains an empty value")
        if text not in cleaned:
            cleaned.append(text)
    return tuple(cleaned)


def _normalize_metadata(
    metadata: dict[str, str] | tuple[tuple[str, str], ...] | list[tuple[str, str]],
) -> tuple[tuple[str, str], ...]:
    if isinstance(metadata, dict):
        items = list(metadata.items())
    elif isinstance(metadata, (tuple, list)):
        items = list(metadata)
    else:
        raise ValueError("metadata must be a mapping or key-value pairs")

    normalized: dict[str, str] = {}
    for pair in items:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError("metadata entries must be (key, value) pairs")
        key = str(pair[0]).strip()
        value = str(pair[1]).strip()
        if not key:
            raise ValueError("metadata key cannot be empty")
        if SECRET_METADATA_PATTERN.search(key):
            raise ValueError(f"metadata key '{key}' is rejected because it resembles a secret")
        normalized[key] = value
    return tuple(sorted(normalized.items()))


@dataclass(frozen=True)
class ProviderSpec:
    """Immutable specification of a coding/orchestration provider slot."""

    provider_id: str
    family: str
    tier: str
    priority: int
    capabilities: tuple[str, ...] = ("code",)
    enabled: bool = True
    policy_tags: tuple[str, ...] = ()
    assumed_free_unlimited: bool = False
    metadata: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        pid = str(self.provider_id).strip()
        if not PROVIDER_ID_PATTERN.fullmatch(pid):
            raise ValueError(f"invalid provider_id '{self.provider_id}'")
        object.__setattr__(self, "provider_id", pid)

        fam = str(self.family).strip().lower()
        if not fam:
            raise ValueError("family cannot be empty")
        object.__setattr__(self, "family", fam)

        tier = str(self.tier).strip().lower()
        if tier not in VALID_TIERS:
            raise ValueError(f"unsupported tier '{self.tier}'; expected one of {sorted(VALID_TIERS)}")
        object.__setattr__(self, "tier", tier)

        if isinstance(self.priority, bool) or not isinstance(self.priority, int) or self.priority < 0:
            raise ValueError("priority must be a non-negative integer")

        if self.assumed_free_unlimited:
            raise ValueError("assumed_free_unlimited cannot be True; quota must be explicitly tracked")

        caps = _normalize_string_tuple(self.capabilities, "capabilities")
        if not caps:
            raise ValueError("capabilities cannot be empty")
        object.__setattr__(self, "capabilities", caps)

        tags = _normalize_string_tuple(self.policy_tags, "policy_tags")
        object.__setattr__(self, "policy_tags", tags)

        object.__setattr__(self, "enabled", bool(self.enabled))
        object.__setattr__(self, "metadata", _normalize_metadata(self.metadata))

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "family": self.family,
            "tier": self.tier,
            "priority": self.priority,
            "capabilities": list(self.capabilities),
            "enabled": self.enabled,
            "policy_tags": list(self.policy_tags),
            "assumed_free_unlimited": self.assumed_free_unlimited,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProviderSpec":
        if not isinstance(data, dict):
            raise ValueError("provider spec data must be a mapping")
        return cls(
            provider_id=data["provider_id"],
            family=data["family"],
            tier=data["tier"],
            priority=data["priority"],
            capabilities=tuple(data.get("capabilities", ("code",))),
            enabled=bool(data.get("enabled", True)),
            policy_tags=tuple(data.get("policy_tags", ())),
            assumed_free_unlimited=bool(data.get("assumed_free_unlimited", False)),
            metadata=data.get("metadata", {}),
        )


class ProviderRegistry:
    """In-memory registry of provider slots sorted deterministically by priority."""

    def __init__(self, specs: list[ProviderSpec] | tuple[ProviderSpec, ...] = ()) -> None:
        self._providers: dict[str, ProviderSpec] = {}
        for spec in specs:
            self.register(spec)

    def register(self, spec: ProviderSpec) -> None:
        if not isinstance(spec, ProviderSpec):
            raise TypeError("spec must be a ProviderSpec instance")
        if spec.provider_id in self._providers:
            raise ValueError(f"duplicate provider_id '{spec.provider_id}'")
        self._providers[spec.provider_id] = spec

    def unregister(self, provider_id: str) -> None:
        if provider_id not in self._providers:
            raise KeyError(f"unknown provider_id '{provider_id}'")
        del self._providers[provider_id]

    def get(self, provider_id: str) -> ProviderSpec | None:
        return self._providers.get(provider_id)

    def list_providers(
        self,
        *,
        enabled_only: bool = False,
        tier: str | None = None,
        capability: str | None = None,
        family: str | None = None,
    ) -> list[ProviderSpec]:
        tier_filter = tier.strip().lower() if tier else None
        cap_filter = capability.strip().lower() if capability else None
        fam_filter = family.strip().lower() if family else None

        result = [
            spec
            for spec in self._providers.values()
            if (not enabled_only or spec.enabled)
            and (tier_filter is None or spec.tier == tier_filter)
            and (cap_filter is None or cap_filter in spec.capabilities)
            and (fam_filter is None or spec.family == fam_filter)
        ]
        result.sort(key=lambda item: (item.priority, item.provider_id))
        return result

    def set_enabled(self, provider_id: str, enabled: bool) -> ProviderSpec:
        existing = self._providers.get(provider_id)
        if existing is None:
            raise KeyError(f"unknown provider_id '{provider_id}'")
        updated = ProviderSpec(
            provider_id=existing.provider_id,
            family=existing.family,
            tier=existing.tier,
            priority=existing.priority,
            capabilities=existing.capabilities,
            enabled=enabled,
            policy_tags=existing.policy_tags,
            assumed_free_unlimited=existing.assumed_free_unlimited,
            metadata=existing.metadata,
        )
        self._providers[provider_id] = updated
        return updated

    def to_dict(self) -> dict[str, Any]:
        return {"providers": [spec.to_dict() for spec in self.list_providers()]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProviderRegistry":
        if not isinstance(data, dict) or not isinstance(data.get("providers"), list):
            raise ValueError("registry data must contain a 'providers' list")
        return cls([ProviderSpec.from_dict(item) for item in data["providers"]])


def default_vitanusa_registry() -> ProviderRegistry:
    """Return baseline ROADMAP.md §6 provider slots with explicit quota assumptions."""

    return ProviderRegistry(
        [
            ProviderSpec(
                provider_id="kilo-primary",
                family="kilo",
                tier="auto_free",
                priority=10,
                capabilities=("plan", "code", "review"),
                policy_tags=("primary", "audit_required"),
                metadata=(("role", "primary"),),
            ),
            ProviderSpec(
                provider_id="kilo-alt-1",
                family="kilo",
                tier="auto_free",
                priority=20,
                capabilities=("code", "review"),
                policy_tags=("fallback", "audit_required"),
                metadata=(("role", "fallback"),),
            ),
            ProviderSpec(
                provider_id="copilot-1",
                family="copilot",
                tier="daily_free",
                priority=30,
                capabilities=("code", "review"),
                policy_tags=("daily_quota_tracked",),
                metadata=(("quota_model", "daily"),),
            ),
            ProviderSpec(
                provider_id="codex-1",
                family="codex",
                tier="monthly_free",
                priority=40,
                capabilities=("plan", "code"),
                policy_tags=("monthly_quota_tracked",),
                metadata=(("quota_model", "monthly"),),
            ),
            ProviderSpec(
                provider_id="agy-1",
                family="agy",
                tier="monthly_free",
                priority=50,
                capabilities=("plan", "code", "review"),
                policy_tags=("monthly_quota_tracked",),
                metadata=(("quota_model", "monthly"),),
            ),
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect VitaNusa non-runtime provider registry.")
    parser.add_argument("--list", action="store_true", help="List registered providers.")
    parser.add_argument("--json", action="store_true", help="Output JSON format.")
    parser.add_argument("--tier", default=None, help="Filter by tier.")
    parser.add_argument("--capability", default=None, help="Filter by capability.")
    parser.add_argument("--enabled-only", action="store_true", help="Include only enabled providers.")
    args = parser.parse_args(argv)

    registry = default_vitanusa_registry()
    providers = registry.list_providers(
        enabled_only=args.enabled_only,
        tier=args.tier,
        capability=args.capability,
    )
    if args.json:
        print(json.dumps({"providers": [item.to_dict() for item in providers]}, indent=2))
        return 0

    for item in providers:
        state = "enabled" if item.enabled else "disabled"
        print(f"{item.priority:02d} {item.provider_id} [{item.family}/{item.tier}] ({state}) caps={','.join(item.capabilities)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
