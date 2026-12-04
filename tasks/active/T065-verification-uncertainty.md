# T065 — Uncertainty handling

**Priority:** P6
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T064
**Owner:** Antigravity
**Claimed at:** 2026-12-04T06:40:00Z
**Claimed files:** `backend/app/verification/__init__.py`, `backend/app/verification/uncertainty.py`, `backend/tests/test_verification_uncertainty.py`, `tasks/active/T065-verification-uncertainty.md`, `tasks/audit/T065.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P6 — Answer Verification` `T060–T066`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan penilai ketidakpastian jujur (*uncertainty handling*) di `backend/app/verification/uncertainty.py`, mengekspor simbol di `backend/app/verification/__init__.py`, dan menambahkan unit test pada `backend/tests/test_verification_uncertainty.py`.

---

## Objective

Menilai tingkat ketidakpastian epistemik jawaban secara deterministik agar sistem tidak bersikap terlalu yakin saat bukti kurang atau bertentangan (`backend/app/verification/uncertainty.py`):

1. `UncertaintyAssessment(level, should_abstain_or_qualify, missing_evidence_reasons, honest_disclosure_id)` dengan `level` dalam `{"low", "moderate", "high"}`.
2. `assess_answer_uncertainty(classification, evidence_bundle, claim_report=None, *, conflict_report=None) -> UncertaintyAssessment`:
   - Untuk situasi darurat (`medical_emergency`), mengembalikan `level="low"`, `should_abstain_or_qualify=False`.
   - Memicu `level="high"` dan `should_abstain_or_qualify=True` apabila ada `conflict_report.has_blocking_conflicts`, atau `requires_dalil` tanpa `has_primary_dalil`, atau pertanyaan faktual tanpa bukti sama sekali, atau `claim_report.supported_ratio < 0.5`.
   - Memicu `level="moderate"` dan `should_abstain_or_qualify=True` apabila ada klaim tak berdasar dengan `supported_ratio >= 0.5` atau `conflict_report.conflicts` non-blocking.
   - Mengembalikan `honest_disclosure_id` dalam bahasa Indonesia yang jujur dan jelas saat kualifikasi/penahanan diperlukan.

## Acceptance criteria

- [x] Ketiadaan dalil primer pada pertanyaan dalil atau adanya konflik *blocking* memicu `level="high"` dan pengungkapan jujur Indonesia.
- [x] Dukungan sebagian (`supported_ratio >= 0.5` dengan klaim minor tanpa bukti) memicu `level="moderate"` dan kualifikasi.
- [x] Bukti lengkap & klaim didukung penuh menghasilkan `level="low"`, `should_abstain_or_qualify=False`.
- [x] `backend/tests/test_verification_uncertainty.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_verification_*.py -v`: **11/11 OK** (1.609s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/verification tests/test_verification_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — penilaian tingkat ketidakpastian, deteksi celah bukti, dan pesan jujur teruji.
- [x] Regression — seluruh unit test verification tetap hijau.
- [x] Architecture consistency — mengintegrasikan `ConflictReport` (`T046`), `EvidenceBundle` (`T061`), dan `ClaimMappingReport` (`T062`).
- [x] Documentation consistency — `T065` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
