# T072 — Citation/provenance regression suite

**Priority:** P7
**Class:** `TEST`
**State:** DONE
**Dependency:** T071
**Owner:** Antigravity
**Claimed at:** 2026-12-04T07:15:00Z
**Claimed files:** `backend/tests/test_citation_provenance_regression.py`, `tasks/active/T072-citation-provenance-regression.md`, `tasks/audit/T072.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Objective

Membangun suite regresi rantai penuh (*end-to-end*) atas sitasi, integritas SHA-256 provenance, pemisahan dalil vs terjemahan vs opini ulama/analisis, deteksi konflik, pemetaan klaim ke bukti, serta gerbang rilis (`T031`–`T035`, `T042`, `T044`–`T046`, `T061`–`T066`) pada `backend/tests/test_citation_provenance_regression.py`.

## Acceptance criteria

- [x] Rantai SHA-256 & provenance chunk (`T031`–`T035`), artikel `Tidur dan Energi Harian`, dan `HybridKnowledgeIndex` terverifikasi deterministik.
- [x] Rantai lapisan Islami (`separate_verse_layers`, `resolve_tafsir_metadata`, `classify_scholarly_positions`, `run_conflict_detection`) lulus tanpa regresi.
- [x] Rantai `retrieve_verified_evidence -> map_claims_to_evidence -> generate_citation_first_answer -> validate_and_format_epistemic_sections -> assess_answer_uncertainty -> review_answer_before_release` terverifikasi menyeluruh.
- [x] `backend/tests/test_citation_provenance_regression.py` lulus 100% tanpa perubahan production code.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_citation_provenance_regression.py -v`: **2/2 OK** (0.777s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q tests/test_citation_provenance_regression.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — hanya menyentuh file yang terdaftar di `Claimed files` (nol perubahan production).
- [x] Correctness — rantai provenance, SHA-256, citation-first, dan epistemic gate teruji penuh.
- [x] Regression — seluruh unit test tetap hijau.
- [x] Documentation consistency — `T072` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Self-review PASS (`TEST`).
