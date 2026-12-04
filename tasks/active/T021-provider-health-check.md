# T021 — Buat health check provider

**Priority:** P2
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T020
**Owner:** Antigravity
**Claimed at:** 2026-12-04T01:16:30Z
**Claimed files:** `scripts/provider_router/__init__.py`, `scripts/provider_router/health.py`, `tests/governance/test_provider_health.py`, `tasks/active/T021-provider-health-check.md`, `tasks/audit/T021.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** not required (`TOOL + TEST`; perkakas non-runtime di `scripts/provider_router/`, nol perubahan production behaviour)

---

## Objective

Menyediakan **Provider Health Check** berbasis stdlib untuk memeriksa ketersediaan, latensi, dan tingkat error provider pada `ProviderRegistry` (`ROADMAP.md` §6):

1. `HealthCheckResult` terstruktur (`provider_id`, `status` dalam `healthy|degraded|unhealthy|unknown`, `latency_ms`, `checked_at`, `error_code`, `detail`, `probe_type`).
2. `ProviderHealthChecker` dengan `register_probe`, `check`, `check_all`, `last_result`, `error_rate` (berdasarkan window riwayat terbatas), `is_available`, serta `summary()`.
3. Penanganan fail-safe tanpa membocorkan traceback/secret: provider tidak terdaftar (`unknown`), provider nonaktif (`unhealthy` / `provider_disabled`), probe belum diset (`unknown` / `probe_not_configured`), latensi melewati ambang (`degraded` / `high_latency`), probe gagal/exception (`unhealthy` / `probe_failed` atau `probe_exception`).

## Acceptance criteria

- [x] `scripts/provider_router/health.py` hanya memakai stdlib Python dan nol perubahan production code.
- [x] Seluruh status kesehatan dan skenario negatif (unregistered, disabled, missing probe, exception, high latency) tertangani aman.
- [x] `tests/governance/test_provider_health.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `python3 -m py_compile scripts/provider_router/__init__.py scripts/provider_router/health.py tests/governance/test_provider_health.py`: PASS.
- `python3 -m unittest tests/governance/test_provider_registry.py tests/governance/test_provider_health.py -v`: **8/8 OK**.
- `python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).
- Nol perubahan production behaviour.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files`.
- [x] Correctness — healthy, degraded high-latency, unhealthy/exception tanpa kebocoran secret, unknown, rolling `error_rate`, dan `check_all` teruji.
- [x] Regression — test `T020` tetap hijau, nol perubahan production code.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §6.
- [x] Documentation consistency — `T021` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
