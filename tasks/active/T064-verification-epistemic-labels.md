# T064 — Distinguish dalil, scholarly opinion, analysis, and inference

**Priority:** P6
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T063
**Owner:** Antigravity
**Claimed at:** 2026-12-04T06:32:00Z
**Claimed files:** `backend/app/verification/__init__.py`, `backend/app/verification/epistemic_labels.py`, `backend/tests/test_verification_epistemic_labels.py`, `tasks/active/T064-verification-epistemic-labels.md`, `tasks/audit/T064.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P6 — Answer Verification` `T060–T066`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan pemisahan label epistemik jawaban (`dalil`, `scholarly_opinion`, `analysis`, `inference`) di `backend/app/verification/epistemic_labels.py`, mengekspor simbol di `backend/app/verification/__init__.py`, dan menambahkan unit test pada `backend/tests/test_verification_epistemic_labels.py`.

---

## Objective

Memisahkan secara eksplisit teks dalil primer, pendapat ulama/tafsir, analisis edukatif, dan inferensi kontekstual dalam setiap jawaban terstruktur pada `backend/app/verification/epistemic_labels.py`:

1. `VALID_ANSWER_LAYERS = frozenset({"dalil", "scholarly_opinion", "analysis", "inference"})`.
2. `LabeledAnswerSection(layer, title, content, citations=())`.
3. `EpistemicSeparationReport(valid, sections, violations, formatted_markdown)`.
4. `validate_and_format_epistemic_sections(sections) -> EpistemicSeparationReport`:
   - Menolak `layer` tak dikenal atau konten kosong.
   - Mewajibkan `dalil` memiliki `citations` non-kosong dan melarang frasa spekulatif (`"mungkin"`, `"menurut saya"`, `"perkiraan pribadi"`, `"asumsi"`) di dalam bagian `dalil`.
   - Mewajibkan `scholarly_opinion` mencantumkan atribusi kitab/ulama pada `citations`.
   - Memformat Markdown dengan header eksplisit: `[Dalil Primer]`, `[Pendapat Ulama / Tafsir]`, `[Analisis Edukatif]`, dan `[Inferensi / Refleksi Kontekstual]`.

## Acceptance criteria

- [x] Bagian `dalil` tanpa sitasi atau berisi kata spekulatif (`"mungkin"`, `"menurut saya"`, dsb.) ditolak (`valid=False`) dengan pesan jelas di `violations`.
- [x] Bagian `scholarly_opinion` tanpa rujukan ditolak (`valid=False`).
- [x] Keempat lapis jawaban sah terformat rapi dan terpisah jelas pada `formatted_markdown`.
- [x] `backend/tests/test_verification_epistemic_labels.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_verification_*.py -v`: **10/10 OK** (0.697s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/verification tests/test_verification_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — penegakan batas `dalil` vs `scholarly_opinion` vs `analysis` vs `inference` teruji.
- [x] Regression — seluruh unit test verification tetap hijau.
- [x] Architecture consistency — melengkapi `scholarly_taxonomy.py` (`T045`).
- [x] Documentation consistency — `T064` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
