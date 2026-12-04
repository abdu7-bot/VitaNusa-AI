# T023 — Buat fallback/retry dengan backoff

**Priority:** P2
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T020
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:20:00Z
**Claimed files:** `scripts/provider_router/__init__.py`, `scripts/provider_router/retry.py`, `tests/governance/test_provider_retry.py`, `tasks/active/T023-provider-fallback-retry.md`, `tasks/audit/T023.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** not required (`TOOL + TEST`; perkakas non-runtime di `scripts/provider_router/`, nol perubahan production behaviour)

---

## Objective

Menyediakan mekanisme **fallback dan retry dengan exponential backoff** berbasis Python stdlib untuk orkestrasi provider (`ROADMAP.md` §6):

1. `ProviderCallError` (`retryable: bool = True`) dan `PermanentProviderError` (`retryable = False` untuk failover langsung tanpa retry).
2. `RetryPolicy` (`max_attempts`, `base_delay_seconds`, `max_delay_seconds`, `backoff_multiplier`, `jitter_ratio`) dan `compute_backoff_delay`.
3. `execute_with_fallback(...)` yang mengembalikan `FallbackOutcome` dengan daftar `AttemptRecord`, `exhausted_providers`, `can_try` guard hook, serta callback `on_success`/`on_failure` tanpa membocorkan exception mentah.

## Acceptance criteria

- [x] `scripts/provider_router/retry.py` hanya memakai stdlib Python dan nol perubahan production code.
- [x] Retry transient dengan backoff eksponensial (dibatasi `max_delay_seconds`) dan failover instan pada `PermanentProviderError` terverifikasi.
- [x] `tests/governance/test_provider_retry.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `python3 -m py_compile scripts/provider_router/__init__.py scripts/provider_router/retry.py tests/governance/test_provider_retry.py`: PASS.
- `python3 -m unittest tests/governance/test_provider_retry.py -v`: **4/4 OK**.
- `python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).
- Nol perubahan production behaviour.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files`.
- [x] Correctness — perhitungan backoff, retry transient, failover instan permanent error, dan skip guard teruji.
- [x] Regression — nol dampak pada production code.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §6.
- [x] Documentation consistency — `T023` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
