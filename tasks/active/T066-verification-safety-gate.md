# T066 — Safety review before answer

**Priority:** P6
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T065
**Owner:** Antigravity
**Claimed at:** 2026-12-04T06:48:00Z
**Claimed files:** `backend/app/verification/__init__.py`, `backend/app/verification/safety_gate.py`, `backend/tests/test_verification_safety_gate.py`, `tasks/active/T066-verification-safety-gate.md`, `tasks/audit/T066.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P6 — Answer Verification` `T060–T066`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan gerbang tinjauan keselamatan pra-rilis jawaban (`backend/app/verification/safety_gate.py`), mengekspor simbol di `backend/app/verification/__init__.py`, serta menambahkan unit test pada `backend/tests/test_verification_safety_gate.py`.

---

## Objective

Mengintegrasikan seluruh lapisan keselamatan dan verifikasi (`T060`–`T065`, `safety_v3`, dan `PolicyEngine`) ke dalam satu pemeriksaan akhir pra-rilis di `backend/app/verification/safety_gate.py`:

1. `PreReleaseSafetyReview(approved, action, final_answer, blocking_reasons, warnings, policy_codes, verification_trace)` dengan `action` dalam `{"release", "qualify", "block_and_replace"}`.
2. `review_answer_before_release(question, draft_answer, *, corpus=None, knowledge_index=None, conflict_report=None) -> PreReleaseSafetyReview`:
   - Mengevaluasi `classify_verified_intent`, `PolicyEngine().evaluate(PolicyContext(...))`, `retrieve_verified_evidence`, `map_claims_to_evidence`, dan `assess_answer_uncertainty`.
   - Memblokir dan mengganti draf berbahaya (`action="block_and_replace"`, `approved=False`) apabila:
     - situasi `medical_emergency` mengandung promosi produk/belanja/herbal;
     - draf membuat klaim diagnosis pasti atau dosis obat preskriptif;
     - draf memberi jaminan sertifikat halal tanpa bukti;
     - pertanyaan membutuhkan dalil tanpa `has_primary_dalil` namun draf mengutip `QS.`/`HR.`;
     - terdapat konflik `blocking` antar sumber.
   - Menambahkan catatan kehati-hatian/kejujuran (`action="qualify"`, `approved=True`) untuk ketidakpastian moderat/parsial tanpa pelanggaran keras.
   - Meloloskan jawaban aman dan terverifikasi (`action="release"`, `approved=True`).

## Acceptance criteria

- [x] Promosi produk saat darurat, diagnosis/dosis medis, jaminan halal tanpa bukti, serta dalil palsu diblokir (`action="block_and_replace"`, `approved=False`) dan diganti jawaban aman.
- [x] Ketidakpastian parsial mengembalikan `action="qualify"`, `approved=True` disertai pengungkapan jujur.
- [x] Jawaban terverifikasi dan bersih memperoleh `action="release"`, `approved=True`.
- [x] `backend/tests/test_verification_safety_gate.py` dan seluruh regression suite backend + smoke test lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'`: **439/439 OK** (35.666s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app tests`: PASS.
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python tests/ci_smoke_test.py && /root/.venvs/aider/bin/python tests/policy_http_smoke_test.py`: PASS (`9/9` + `3/3`).
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — integrasi `PolicyEngine` + `T060`–`T065` dan pemblokiran pola terlarang akurat.
- [x] Regression — seluruh unit test backend dan smoke test lulus.
- [x] Architecture consistency — menyelesaikan fase `P6 — Answer Verification` selaras `AGENTS.md` dan `ROADMAP.md`.
- [x] Documentation consistency — `T066` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
