# T073 — Observability and health dashboard

**Priority:** P7
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T072
**Owner:** Antigravity
**Claimed at:** 2026-12-04T07:25:00Z
**Claimed files:** `backend/app/observability.py`, `backend/app/main.py`, `backend/tests/test_observability_dashboard.py`, `tasks/active/T073-observability-health-dashboard.md`, `tasks/audit/T073.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P7 — Production` `T073`) termasuk penambahan metrik dan endpoint *read-only* `GET /health/dashboard` tanpa mengubah skema `GET /health`.
**Approved files/objective:** Membuat `backend/app/observability.py`, menghubungkan `RuntimeMetrics` serta `GET /health/dashboard` pada `backend/app/main.py`, dan menambahkan unit/HTTP test pada `backend/tests/test_observability_dashboard.py`.

---

## Objective

Menambahkan kemampuan observabilitas ringan dan dashboard kesehatan sistem produksi tanpa mengubah perilaku endpoint lama (`GET /health`, `POST /ask`):

1. `backend/app/observability.py`: `RuntimeMetrics` thread-safe (*uptimeSeconds*, *totalRequests*, *askRequests*, *emergencyTriggers*, *errorResponses*, *avgLatencyMs*) dan `build_health_dashboard(app_state, metrics)` yang melaporkan status layanan, status korpus Al-Qur'an/Hadits, jumlah chunk pada `HybridKnowledgeIndex` (`T035`), kesiapan subsistem (`knowledgeEngine`, `islamicLayer`, `arabicVerification`, `answerVerification`), serta metrik runtime.
2. `backend/app/main.py`: mengaitkan middleware pengukuran latensi/request serta endpoint `GET /health/dashboard` dengan tetap menjaga `GET /health` 100% tidak berubah.

## Acceptance criteria

- [x] `GET /health` tetap mengembalikan skema lama (`status`, `islamicCorpus`, `islamicCorpusAudit`) tanpa regresi.
- [x] `GET /health/dashboard` mengembalikan HTTP `200` dengan `knowledgeIndexChunks > 10`, `capabilities`, dan `metrics` yang bertambah sesuai jumlah request.
- [x] `backend/tests/test_observability_dashboard.py`, `ci_smoke_test.py`, dan `policy_http_smoke_test.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_observability_dashboard.py -v`: **1/1 OK** (1.164s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python tests/ci_smoke_test.py && /root/.venvs/aider/bin/python tests/policy_http_smoke_test.py`: PASS (`9/9` + `3/3`).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/observability.py app/main.py tests/test_observability_dashboard.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — penghitungan metrik thread-safe, `knowledgeIndexChunks`, dan endpoint dashboard akurat.
- [x] Regression — seluruh `ci_smoke_test.py`, `policy_http_smoke_test.py`, dan suite backend tetap hijau.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §12 dan `T035`/`P4`–`P6`.
- [x] Documentation consistency — `T073` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
