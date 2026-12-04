# T025 — Integrasikan Kilo sebagai provider utama/fallback

**Priority:** P2
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T024
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:23:30Z
**Claimed files:** `scripts/provider_router/__init__.py`, `scripts/provider_router/kilo.py`, `tests/governance/test_provider_kilo.py`, `tasks/active/T025-kilo-provider-integration.md`, `tasks/audit/T025.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** not required (`TOOL + TEST`; perkakas non-runtime di `scripts/provider_router/`, nol perubahan production behaviour)

---

## Objective

Mengintegrasikan slot provider **Kilo** sebagai provider utama dan fallback terorkestrasi (`ROADMAP.md` §6) di atas `ProviderRegistry`, `ProviderHealthChecker`, `QuotaTracker`, `CircuitBreakerRegistry`, dan `execute_with_fallback`:

1. `ProviderExecutionResult` terstruktur (`provider_id`, `family`, `status`, `output`, `tokens_used`, `dry_run`, `error_code`).
2. `KiloProviderAdapter` yang mendukung mode aman `dry_run=True` tanpa koneksi jaringan serta runner injectable untuk pengujian.
3. `ProviderOrchestrator` yang menggabungkan filter kapabilitas/family, guard circuit-breaker/quota/health, pencatatan pemakaian kuota saat sukses, serta pencatatan kegagalan pada circuit breaker.
4. `build_kilo_orchestrator()` dengan slot `kilo-primary`, `kilo-alt-1`, dan `kilo-alt-2` berkuota eksplisit (`assumed_free_unlimited=False`).

## Acceptance criteria

- [x] `scripts/provider_router/kilo.py` hanya memakai stdlib Python dan nol perubahan production code.
- [x] `kilo-primary` dipilih pertama; gagal/trip atau habis kuota beralih otomatis ke `kilo-alt-1` / `kilo-alt-2`.
- [x] `tests/governance/test_provider_kilo.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `python3 -m py_compile scripts/provider_router/__init__.py scripts/provider_router/kilo.py tests/governance/test_provider_kilo.py`: PASS.
- `python3 -m unittest tests/governance/test_provider_kilo.py -v`: **3/3 OK**.
- `python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).
- Nol perubahan production behaviour.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files`.
- [x] Correctness — `ProviderOrchestrator`, `KiloProviderAdapter`, circuit-breaker trip + skip, dan failover kuota habis teruji.
- [x] Regression — nol dampak pada production code.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §6.
- [x] Documentation consistency — `T025` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
