# T026 — Siapkan adapter Copilot, Codex, dan Agy tanpa menganggap quota gratis selalu tersedia

**Priority:** P2
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T025
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:25:15Z
**Claimed files:** `scripts/provider_router/__init__.py`, `scripts/provider_router/adapters.py`, `tests/governance/test_provider_adapters.py`, `tasks/active/T026-copilot-codex-agy-adapters.md`, `tasks/audit/T026.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** not required (`TOOL + TEST`; perkakas non-runtime di `scripts/provider_router/`, nol perubahan production behaviour)

---

## Objective

Menyiapkan adapter non-runtime untuk **Copilot**, **Codex**, dan **Agy** di atas `ProviderOrchestrator` tanpa pernah mengasumsikan kuota gratis selalu tersedia (`ROADMAP.md` §6):

1. `QuotaUnavailableError` (`PermanentProviderError`, `error_code="quota_unavailable"`, `retryable=False`).
2. `ManagedQuotaAdapter` yang melakukan pemeriksaan kuota eksplisit (fail-closed) sebelum eksekusi dan menolak spec dengan `assumed_free_unlimited=True`.
3. `CopilotProviderAdapter` (`daily_free`), `CodexProviderAdapter` (`monthly_free`), `AgyProviderAdapter` (`monthly_free`), serta `build_full_vitanusa_orchestrator()` yang merangkai `kilo-primary -> kilo-alt-1 -> copilot-1 -> codex-1 -> agy-1`.
4. CLI `python3 -m scripts.provider_router.adapters --status --json` untuk smoke check status penuh orchestrator.

## Acceptance criteria

- [x] `scripts/provider_router/adapters.py` hanya memakai stdlib Python dan nol perubahan production code.
- [x] Setiap adapter menolak eksekusi (`QuotaUnavailableError` / fail-closed) jika policy kuota tidak ada atau habis.
- [x] Rantai fallback penuh `Kilo -> Copilot -> Codex -> Agy` serta kegagalan terkontrol saat semua kuota habis teruji.
- [x] CLI `--status --json` dan seluruh unit test `tests/governance/test_provider_*.py` lulus 100%.

## Validasi & Outcome log

- `python3 -m py_compile scripts/provider_router/__init__.py scripts/provider_router/registry.py scripts/provider_router/health.py scripts/provider_router/quota.py scripts/provider_router/retry.py scripts/provider_router/circuit_breaker.py scripts/provider_router/kilo.py scripts/provider_router/adapters.py`: PASS.
- `python3 -m unittest tests/governance/test_provider_registry.py tests/governance/test_provider_health.py tests/governance/test_provider_quota.py tests/governance/test_provider_retry.py tests/governance/test_provider_circuit_breaker.py tests/governance/test_provider_kilo.py tests/governance/test_provider_adapters.py -v`: **25/25 OK**.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).
- Nol perubahan production behaviour.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files`.
- [x] Correctness — adapter Copilot/Codex/Agy fail-closed saat kuota kosong/habis, rantai fallback penuh teruji.
- [x] Regression — seluruh 25 test provider router P2 (`T020–T026`) lulus.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §6.
- [x] Documentation consistency — `T026` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
