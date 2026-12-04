# T075 — End-to-end autonomous smoke test

**Priority:** P7
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T074
**Owner:** Antigravity
**Claimed at:** 2026-12-04T07:45:00Z
**Claimed files:** `scripts/e2e_autonomous_smoke.py`, `backend/tests/test_e2e_autonomous_smoke.py`, `tasks/active/T075-e2e-autonomous-smoke.md`, `tasks/audit/T075.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Objective

Menambahkan *end-to-end autonomous smoke runner* terpadu (`scripts/e2e_autonomous_smoke.py` beserta unit test `backend/tests/test_e2e_autonomous_smoke.py`) yang memverifikasi kesiapan seluruh stack produksi VitaNusa AI dalam satu eksekusi otonom:

1. **HTTP Stack (`FastAPI TestClient`):** `/`, `/health`, `/health/dashboard`, `/islamic/verses/1/1`, serta `/ask` untuk skenario darurat (`danger_sign`, nol produk/artikel), edukasi tidur (`health_general`), klaim produk (`product_claim`), dan rujukan ayat `QS 2:168`.
2. **Arabic Verification (`P5`):** `run_arabic_verification_pipeline` pada ayat `1:1` (`confidence_level="high"`, `verified=True`).
3. **Answer Verification Gate (`P6`):** `review_answer_before_release` memblokir promosi produk saat darurat maupun sitasi dalil rekaan.
4. **Provider Router (`P2`):** `build_default_router().status_snapshot()` melaporkan registri penyedia aktif tanpa error.
5. **Backup & Recovery (`T074`):** `run_backup_recovery_drill()` lulus snapshot + SQLite online `.backup()` + penolakan berkas korup.

## Acceptance criteria

- [x] `/root/.venvs/aider/bin/python scripts/e2e_autonomous_smoke.py --json` melaporkan `status: "passed"` dengan seluruh 5 tahapan hijau.
- [x] `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_e2e_autonomous_smoke.py -v` lulus 100%.
- [x] Seluruh `tasks/TODO.md` (83/83 item) berstatus selesai dan seluruh suite backend/frontend/governance lulus pasca reload server live.

## Validasi & Outcome log

- `/root/.venvs/aider/bin/python scripts/e2e_autonomous_smoke.py --json`: **PASSED** (`http_api_stack`: 8 checks, `arabic_verification`: score `1.0`, `answer_safety_gate`: 2 checks, `provider_router`: 5 providers, `backup_recovery_drill`: passed).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_e2e_autonomous_smoke.py -v`: **1/1 OK** (2.879s).
- `python3 -m py_compile scripts/e2e_autonomous_smoke.py backend/tests/test_e2e_autonomous_smoke.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — hanya menyentuh file yang terdaftar di `Claimed files` (`TOOL + TEST`, nol perubahan production code).
- [x] Correctness — kelima subsistem inti teruji *end-to-end* tanpa mock menyesatkan.
- [x] Regression — seluruh suite backend, frontend, dan governance tetap hijau.
- [x] Documentation consistency — `T075` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
