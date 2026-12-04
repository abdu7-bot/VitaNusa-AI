# T022 — Buat quota tracking

**Priority:** P2
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T020
**Owner:** Antigravity
**Claimed at:** 2026-12-04T01:18:10Z
**Claimed files:** `scripts/provider_router/__init__.py`, `scripts/provider_router/quota.py`, `tests/governance/test_provider_quota.py`, `tasks/active/T022-provider-quota-tracking.md`, `tasks/audit/T022.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** not required (`TOOL + TEST`; perkakas non-runtime di `scripts/provider_router/`, nol perubahan production behaviour)

---

## Objective

Menyediakan **Quota Tracking** berbasis Python stdlib untuk mencatat dan menegakkan batas pemakaian kuota tiap provider pada `ProviderRegistry` (`ROADMAP.md` §6, tanpa menganggap kuota gratis selalu tersedia):

1. `QuotaPolicy` tervalidasi (`provider_id`, `window` dalam `hourly|daily|monthly|total`, `limit_requests`, `limit_tokens`, `warn_ratio`), mewajibkan minimal satu batas (`limit_requests` atau `limit_tokens`) agar kuota tidak pernah tak terbatas secara tidak sengaja.
2. `QuotaSnapshot` terstruktur dengan sisa kuota, `exhausted`, `warning`, dan `period_key`.
3. `QuotaTracker` dengan `period_key_for`, `set_policy`, `can_consume` (fail-closed bila `require_explicit_policy=True` dan policy belum diset; menolak argumen negatif), `record_usage`, `get_snapshot`, `reset`, `summary()`, auto-rollover saat periode berganti, serta persistensi JSON atomik (`tempfile` + `os.replace`) saat `state_path` diberikan.

## Acceptance criteria

- [x] `scripts/provider_router/quota.py` hanya memakai stdlib Python dan nol perubahan production code.
- [x] Policy tanpa batas eksplisit dan pemakaian negatif ditolak (`ValueError`); `can_consume` fail-closed jika belum dikonfigurasi.
- [x] Auto-rollover (`hourly`, `daily`, `monthly`) dan persistensi JSON atomik terverifikasi.
- [x] `tests/governance/test_provider_quota.py` lulus seluruh kasus uji.

## Validasi & Outcome log

- `python3 -m py_compile scripts/provider_router/__init__.py scripts/provider_router/registry.py scripts/provider_router/health.py scripts/provider_router/quota.py`: PASS.
- `python3 -m unittest tests/governance/test_provider_registry.py tests/governance/test_provider_health.py tests/governance/test_provider_quota.py -v`: **12/12 OK**.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).
- Nol perubahan production behaviour.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files`.
- [x] Correctness — validasi policy kuota eksplisit, fail-closed, batas peringatan, exhaustion, rollover periodik, dan persistensi JSON atomik teruji.
- [x] Regression — test `T020` & `T021` tetap hijau, nol perubahan production code.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §6.
- [x] Documentation consistency — `T022` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
