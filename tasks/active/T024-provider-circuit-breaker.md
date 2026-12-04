# T024 — Buat circuit breaker

**Priority:** P2
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T021
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:21:45Z
**Claimed files:** `scripts/provider_router/__init__.py`, `scripts/provider_router/circuit_breaker.py`, `tests/governance/test_provider_circuit_breaker.py`, `tasks/active/T024-provider-circuit-breaker.md`, `tasks/audit/T024.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** not required (`TOOL + TEST`; perkakas non-runtime di `scripts/provider_router/`, nol perubahan production behaviour)

---

## Objective

Menyediakan **Circuit Breaker** berbasis Python stdlib untuk mencegah pengiriman berulang ke provider yang gagal terus-menerus (`ROADMAP.md` §6):

1. `CircuitBreakerConfig` tervalidasi (`failure_threshold`, `recovery_timeout_seconds`, `half_open_max_probes`, `success_threshold`).
2. `CircuitSnapshot` terstruktur (`closed`, `open`, `half_open`, jumlah kegagalan/keberhasilan beruntun, `opened_at`, `retry_after_seconds`).
3. `CircuitBreakerRegistry` dengan `allow_request`, `record_success`, `record_failure`, `get_snapshot`, `reset`, dan `summary()`.

## Acceptance criteria

- [x] `scripts/provider_router/circuit_breaker.py` hanya memakai stdlib Python dan nol perubahan production code.
- [x] Transisi `closed -> open -> half_open -> closed` serta re-open instan saat `half_open` gagal terverifikasi.
- [x] `tests/governance/test_provider_circuit_breaker.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `python3 -m py_compile scripts/provider_router/__init__.py scripts/provider_router/circuit_breaker.py tests/governance/test_provider_circuit_breaker.py`: PASS.
- `python3 -m unittest tests/governance/test_provider_circuit_breaker.py -v`: **3/3 OK**.
- `python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).
- Nol perubahan production behaviour.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files`.
- [x] Correctness — siklus closed/open/half-open, probe cap, re-open instan, dan reset teruji.
- [x] Regression — nol dampak pada production code.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §6.
- [x] Documentation consistency — `T024` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
