from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.provider_router.registry import (  # noqa: E402
    ProviderRegistry,
    ProviderSpec,
    VALID_TIERS,
    default_vitanusa_registry,
)


class ProviderRegistryTests(unittest.TestCase):
    def test_registration_and_deterministic_priority_ordering(self) -> None:
        registry = ProviderRegistry()
        registry.register(ProviderSpec("b-slot", "copilot", "daily_free", 20))
        registry.register(ProviderSpec("a-slot", "kilo", "auto_free", 10))
        registry.register(ProviderSpec("c-slot", "codex", "monthly_free", 20))

        ordered = [item.provider_id for item in registry.list_providers()]
        self.assertEqual(ordered, ["a-slot", "b-slot", "c-slot"])

    def test_filtering_by_enabled_tier_capability_and_family(self) -> None:
        registry = default_vitanusa_registry()
        registry.set_enabled("copilot-1", False)

        enabled_ids = [p.provider_id for p in registry.list_providers(enabled_only=True)]
        self.assertNotIn("copilot-1", enabled_ids)

        monthly = [p.provider_id for p in registry.list_providers(tier="monthly_free")]
        self.assertEqual(monthly, ["codex-1", "agy-1"])

        planners = [p.provider_id for p in registry.list_providers(capability="plan")]
        self.assertEqual(planners, ["kilo-primary", "codex-1", "agy-1"])

        kilo = [p.provider_id for p in registry.list_providers(family="kilo")]
        self.assertEqual(kilo, ["kilo-primary", "kilo-alt-1"])

    def test_rejects_duplicate_invalid_and_secret_metadata(self) -> None:
        registry = ProviderRegistry([ProviderSpec("slot-1", "kilo", "auto_free", 1)])
        with self.assertRaises(ValueError):
            registry.register(ProviderSpec("slot-1", "kilo", "auto_free", 2))

        for bad_id in ("", "Bad_Upper", "../escape", "has space"):
            with self.subTest(bad_id=bad_id):
                with self.assertRaises(ValueError):
                    ProviderSpec(bad_id, "kilo", "auto_free", 1)

        with self.assertRaises(ValueError):
            ProviderSpec("bad-tier", "kilo", "unlimited_free", 1)

        with self.assertRaises(ValueError):
            ProviderSpec("neg-prio", "kilo", "auto_free", -1)

        with self.assertRaises(ValueError):
            ProviderSpec("free-assumed", "kilo", "auto_free", 1, assumed_free_unlimited=True)

        for secret_key in ("api_key", "API-KEY", "auth_token", "client_secret", "password"):
            with self.subTest(secret_key=secret_key):
                with self.assertRaises(ValueError):
                    ProviderSpec("sec-meta", "kilo", "auto_free", 1, metadata={secret_key: "val"})

    def test_unregister_and_missing_set_enabled_raise_key_error(self) -> None:
        registry = ProviderRegistry([ProviderSpec("slot-1", "kilo", "auto_free", 1)])
        registry.unregister("slot-1")
        self.assertIsNone(registry.get("slot-1"))

        with self.assertRaises(KeyError):
            registry.unregister("slot-1")
        with self.assertRaises(KeyError):
            registry.set_enabled("missing", False)

    def test_roundtrip_serialization_and_default_registry_cli_smoke(self) -> None:
        registry = default_vitanusa_registry()
        restored = ProviderRegistry.from_dict(registry.to_dict())
        self.assertEqual(restored.to_dict(), registry.to_dict())
        self.assertTrue(all(p.tier in VALID_TIERS and not p.assumed_free_unlimited for p in restored.list_providers()))

        proc = subprocess.run(
            [sys.executable, "-m", "scripts.provider_router.registry", "--list", "--json"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(len(payload["providers"]), 5)


if __name__ == "__main__":
    unittest.main()
