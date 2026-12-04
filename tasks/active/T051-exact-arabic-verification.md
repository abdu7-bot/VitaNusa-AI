# T051 — Exact Arabic text verification

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T050
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:55:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/exact_verifier.py`, `backend/tests/test_arabic_exact_verifier.py`, `tasks/active/T051-exact-arabic-verification.md`, `tasks/audit/T051.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan verifikasi kecocokan persis teks Arab pada `backend/app/arabic/exact_verifier.py`, mengekspor simbol di `backend/app/arabic/__init__.py`, dan menambahkan unit test pada `backend/tests/test_arabic_exact_verifier.py`.

---

## Objective

Mengimplementasikan verifikasi presisi tingkat huruf/harakat untuk teks Arab terhadap sumber primer di `backend/app/arabic/exact_verifier.py`:

1. `ExactArabicVerificationResult(match_level, exact_match, normalized_match, expected_text, actual_text, first_diff_index, reference_key, source_id)` dengan `match_level` dalam `{"exact_uthmani", "diacritic_insensitive_match", "mismatch"}`.
2. `verify_exact_arabic_text(actual_text, expected_text, *, reference_key="", source_id="")` yang memeriksa kecocokan NFC penuh (`exact_uthmani`), kecocokan konsonan/rangka kata via `normalize_arabic_script` (`diacritic_insensitive_match`), serta indeks perbedaan pertama (`first_diff_index`).
3. `verify_against_quran_corpus(corpus, surah, ayah, text)` yang mencocokkan teks kandidat terhadap `corpus.get_verse(surah, ayah).text_uthmani`.

## Acceptance criteria

- [x] Teks identik mengembalikan `match_level="exact_uthmani"`, `exact_match=True`, `normalized_match=True`, `first_diff_index=None`.
- [x] Teks benar secara konsonan namun tanpa harakat/tatweel mengembalikan `match_level="diacritic_insensitive_match"`, `exact_match=False`, `normalized_match=True`.
- [x] Perbedaan huruf mengembalikan `match_level="mismatch"` beserta `first_diff_index` yang akurat.
- [x] `backend/tests/test_arabic_exact_verifier.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_normalizer.py tests/test_arabic_exact_verifier.py -v`: **3/3 OK** (0.800s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/arabic tests/test_arabic_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — deteksi exact, diacritic-insensitive, mismatch index, dan lookup corpus akurat.
- [x] Regression — seluruh unit test Arabic tetap hijau.
- [x] Architecture consistency — memanfaatkan `normalizer.py` dan `IslamicCorpus` tanpa duplikasi.
- [x] Documentation consistency — `T051` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
