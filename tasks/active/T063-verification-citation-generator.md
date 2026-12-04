# T063 — Citation-first answer generation

**Priority:** P6
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T062
**Owner:** Antigravity
**Claimed at:** 2026-12-04T06:24:00Z
**Claimed files:** `backend/app/verification/__init__.py`, `backend/app/verification/citation_generator.py`, `backend/tests/test_verification_citation_generator.py`, `tasks/active/T063-verification-citation-generator.md`, `tasks/audit/T063.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P6 — Answer Verification` `T060–T066`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan pembentuk jawaban berorientasi sitasi terlebih dahulu (*citation-first*) di `backend/app/verification/citation_generator.py`, mengekspor simbol di `backend/app/verification/__init__.py`, serta menambahkan unit test pada `backend/tests/test_verification_citation_generator.py`.

---

## Objective

Menjamin jawaban terverifikasi selalu mendahulukan bukti terkurasi sebelum sintesis di `backend/app/verification/citation_generator.py`:

1. `CitationFirstAnswer(answer_markdown, citations, used_evidence_ids, grounded)`.
2. `generate_citation_first_answer(question, classification, evidence_bundle, *, synthesis_text=None) -> CitationFirstAnswer`:
   - Untuk `verification_domain == "medical_emergency"` atau `evidence_bundle.suppressed_for_safety`, mengeluarkan arahan pertolongan medis darurat seketika tanpa daftar produk/artikel (`grounded=True`, `citations=()`).
   - Bila `evidence_bundle.items` tersedia, menyusun blok **Sumber Terverifikasi** bernomor `[1]`, `[2]`, ... terlebih dahulu, lalu sintesis terlabel yang merujuk penanda `[1]` dst.
   - Bila bukti kosong untuk pertanyaan non-darurat, mengembalikan penolakan jujur (`grounded=False`) tanpa mengarang dalil atau klaim medis.

## Acceptance criteria

- [x] Jawaban non-darurat berbukti selalu menempatkan blok `Sumber Terverifikasi` sebelum ringkasan/sintesis serta merujuk `[1]` dst.
- [x] Kueri darurat menghasilkan panduan keselamatan segera tanpa sitasi produk/artikel.
- [x] Kueri tanpa bukti menghasilkan `grounded=False` dan tidak memproduksi dalil fiktif.
- [x] `backend/tests/test_verification_citation_generator.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_verification_*.py -v`: **8/8 OK** (0.680s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/verification tests/test_verification_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — format citation-first, fallback darurat, dan penanganan bukti kosong akurat.
- [x] Regression — seluruh unit test verification tetap hijau.
- [x] Architecture consistency — memanfaatkan `EvidenceBundle` dan `VerifiedIntentClassification`.
- [x] Documentation consistency — `T063` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
