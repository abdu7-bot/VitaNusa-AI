# T045 — Implementasikan pemisahan ijma', ikhtilaf, dan pendapat ulama

**Priority:** P4
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T044
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:32:00Z
**Claimed files:** `backend/app/islamic/__init__.py`, `backend/app/islamic/scholarly_taxonomy.py`, `backend/tests/test_scholarly_taxonomy.py`, `tasks/active/T045-scholarly-epistemic-taxonomy.md`, `tasks/audit/T045.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P4 — Islamic Knowledge Layer` `T041–T046`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan klasifikasi dan pemisahan tingkat epistemik (`ijma`, `jumhur`, `ikhtilaf`, `single_scholar_opinion`, `contemporary_ijtihad`) di `backend/app/islamic/scholarly_taxonomy.py`, mengekspor simbol publik di `backend/app/islamic/__init__.py`, dan menambahkan unit test pada `backend/tests/test_scholarly_taxonomy.py`.

---

## Objective

Memastikan sistem tidak mencampuradukkan konsensus (`ijma'`), mayoritas (`jumhur`), perbedaan pendapat (`ikhtilaf`), dan pandangan ulama perorangan/ijtihad kontemporer:

1. `VALID_EPISTEMIC_LEVELS = frozenset({"ijma", "jumhur", "ikhtilaf", "single_scholar_opinion", "contemporary_ijtihad"})`.
2. `ScholarlyClaim(topic_slug, epistemic_level, summary, scholar_or_madhhab, citation_ref, dalil_refs=())` yang menolak klaim tanpa `citation_ref`, tanpa `scholar_or_madhhab`, atau tingkat epistemik tak dikenal.
3. `TopicConsensusBundle(topic_slug, dominant_level, positions, requires_neutral_ikhtilaf_framing, disclaimer)`.
4. `classify_scholarly_positions(topic_slug, positions)` yang memetakan `VerifiedScholarlyPosition` maupun `ScholarlyClaim`, tidak pernah mempromosikan `ikhtilaf` atau pendapat tunggal menjadi `ijma`, dan mengaktifkan `requires_neutral_ikhtilaf_framing=True` bila terdapat perbedaan pendapat.
5. `format_epistemic_summary_id(bundle)` yang menyajikan bingkai edukasi netral dan non-fatwa final dalam bahasa Indonesia.

## Acceptance criteria

- [x] Seluruh tingkat epistemik divalidasi ketat dan klaim tanpa rujukan (`citation_ref`) ditolak.
- [x] `classify_scholarly_positions` memisahkan `ijma`, `jumhur`, `ikhtilaf`, dan pendapat tunggal serta menegakkan `requires_neutral_ikhtilaf_framing`.
- [x] `format_epistemic_summary_id` menyertakan label epistemik jelas dan disclaimer non-fatwa final.
- [x] `backend/tests/test_scholarly_taxonomy.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_scholarly_taxonomy.py tests/test_tafsir_metadata.py tests/test_islamic_text_separation.py tests/test_quran_validator.py -v`: **10/10 OK** (0.889s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/islamic tests/test_scholarly_taxonomy.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — pemetaan alias, guardrail non-promosi ke `ijma`, dan formatting teruji.
- [x] Regression — seluruh suite Islamic tetap hijau.
- [x] Architecture consistency — selaras dengan `AGENTS.md`, `ROADMAP.md`, dan `T044`.
- [x] Documentation consistency — `T045` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
