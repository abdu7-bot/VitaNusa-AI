#!/usr/bin/env python3
"""Governance & hardening checks for self-hosting VPS portability artifacts (OP001)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEPLOY_DIR = REPO_ROOT / "deploy" / "self-host"


class SelfHostConfigTests(unittest.TestCase):
    def test_required_artifacts_exist_and_have_no_secrets(self) -> None:
        expected = (
            "Dockerfile.backend",
            "Caddyfile",
            "docker-compose.yml",
            "vitanusa-backend.service",
            "README.md",
        )
        for name in expected:
            path = DEPLOY_DIR / name
            self.assertTrue(path.is_file(), f"missing self-host artifact: {path}")
            content = path.read_text(encoding="utf-8")
            self.assertFalse(
                re.search(r"sk-[a-zA-Z0-9]{12,}|ghp_[a-zA-Z0-9]{12,}|AIza[0-9A-Za-z\-_]{16,}", content),
                f"hardcoded credential-like string found in {name}",
            )

    def test_dockerfile_builds_pinned_corpus_and_drops_privileges(self) -> None:
        dockerfile = (DEPLOY_DIR / "Dockerfile.backend").read_text(encoding="utf-8")
        self.assertIn("--source-pins docs/architecture/islamic-source-pins.json", dockerfile)
        self.assertIn("--hadith-curation-manifest docs/architecture/hadith-curation-manifest.json", dockerfile)
        self.assertIn("--built-by \"docker-selfhost-build\"", dockerfile)
        self.assertIn("VITANUSA_REQUIRE_ISLAMIC_CORPUS=true", dockerfile)
        self.assertIn("VITANUSA_FEEDBACK_STORE_PATH=/var/lib/vitanusa/feedback_queue.jsonl", dockerfile)
        self.assertIn("VITANUSA_AUDIT_LOG_PATH=/var/lib/vitanusa/audit.log", dockerfile)
        self.assertIn("USER vitanusa", dockerfile)
        self.assertIn("HEALTHCHECK", dockerfile)
        self.assertIn("--no-proxy-headers", dockerfile)

    def test_compose_and_caddy_and_systemd_enforce_hardening_and_routes(self) -> None:
        compose = (DEPLOY_DIR / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn("read_only: true", compose)
        self.assertIn("no-new-privileges:true", compose)
        self.assertIn("cap_drop:", compose)
        self.assertIn('VITANUSA_REQUIRE_ISLAMIC_CORPUS: "true"', compose)
        self.assertIn("vitanusa_state:/var/lib/vitanusa", compose)
        self.assertIn("VITANUSA_FEEDBACK_STORE_PATH: /var/lib/vitanusa/feedback_queue.jsonl", compose)

        caddy = (DEPLOY_DIR / "Caddyfile").read_text(encoding="utf-8")
        for token in (
            "/health",
            "/ask",
            "/islamic/*",
            "/navigator/*",
            "/feedback",
            "/feedback/*",
            "reverse_proxy backend:8000",
            "X-Content-Type-Options",
        ):
            self.assertIn(token, caddy)

        systemd = (DEPLOY_DIR / "vitanusa-backend.service").read_text(encoding="utf-8")
        for token in (
            "NoNewPrivileges=true",
            "ProtectSystem=strict",
            "PrivateTmp=true",
            "StateDirectory=vitanusa",
            "ReadWritePaths=/var/lib/vitanusa",
            "VITANUSA_FEEDBACK_STORE_PATH=/var/lib/vitanusa/feedback_queue.jsonl",
            "VITANUSA_TRUSTED_PROXY_IPS=127.0.0.1,::1",
            "VITANUSA_REQUIRE_ISLAMIC_CORPUS=true",
        ):
            self.assertIn(token, systemd)

        readme = (DEPLOY_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("VITE_ISLAMIC_API_BASE=https://domain-anda.example", readme)
        self.assertIn("VITE_NUSA_BACKEND_ASK_URL=https://domain-anda.example/ask", readme)
        self.assertIn("VITANUSA_TRUSTED_PROXY_IPS", readme)


if __name__ == "__main__":
    unittest.main()
