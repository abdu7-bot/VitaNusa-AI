# T055 — Syntax/nahwu verification

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T054
**Owner:** Antigravity
**Claimed at:** 2026-12-04T05:25:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/syntax.py`, `backend/tests/test_arabic_syntax.py`, `tasks/active/T055-arabic-syntax-nahwu.md`, `tasks/audit/T055.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan verifikasi i'rab/sintaksis Arab (*ilmu nahwu*) berbasis `IslamicCorpus` di `backend/app/arabic/syntax.py`, mengekspor simbol di `backend/app/arabic/__init__.py`, serta menambahkan unit test pada `backend/tests/test_arabic_syntax.py`.

---

## Objective

Mengimplementasikan verifikasi peran kasus/sintaksis bahasa Arab (*ilmu nahwu*: marfu'/rafa', manshub/nashab, majrur/jar) di `backend/app/arabic/syntax.py`:

1. `CASE_ROLE_LABELS_ID = {"NOM": "marfu' (rafa')", "ACC": "manshub (nashab)", "GEN": "majrur (jar)"}`.
2. `NahwuWordRole(word_position, surface_arabic, pos_tag, case_role, case_label_id, verified_against_corpus, source_id)` dan `NahwuClaimCheck(word_position, supported, expected_case, claimed_case, reason)`.
3. `verify_verse_nahwu(corpus, surah_number, ayah_number) -> tuple[NahwuWordRole, ...]` membaca `word.syntax_role` dan memindai fitur kasus (`NOM`, `ACC`, `GEN`) pada `word.segments`.
4. `verify_case_claim(corpus, surah_number, ayah_number, word_position, claimed_case) -> NahwuClaimCheck` mendukung kode kanonikal (`NOM`, `ACC`, `GEN`) maupun istilah Indonesia/Arab (*rafa*, *marfu*, *nashab*, *manshub*, *jar*, *majrur*).

## Acceptance criteria

- [x] `verify_verse_nahwu(corpus, 1, 1)` mendeteksi peran `GEN` (`majrur (jar)`), dan `1:2` posisi 1 (`ٱلْحَمْدُ`) mengembalikan `NOM` (`marfu' (rafa')`).
- [x] `verify_case_claim` menerima alias sah (`majrur`, `GEN`, `marfu'`, `NOM`) dan menolak klaim i'rab yang keliru.
- [x] `backend/tests/test_arabic_syntax.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_*.py -v`: **9/9 OK** (1.678s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/arabic tests/test_arabic_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — ekstraksi i'rab, normalisasi alias nahwu, dan verifikasi klaim akurat.
- [x] Regression — seluruh unit test Arabic tetap hijau.
- [x] Architecture consistency — selaras dengan `WordMorphology.syntax_role`.
- [x] Documentation consistency — `T055` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
