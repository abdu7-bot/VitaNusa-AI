# T041 — Implementasikan validasi teks Arab Al-Qur'an

**Priority:** P4
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T040
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:05:00Z
**Claimed files:** `backend/app/islamic/__init__.py`, `backend/app/islamic/quran_validator.py`, `backend/tests/test_quran_validator.py`, `tasks/active/T041-quran-arabic-validation.md`, `tasks/audit/T041.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P4 — Islamic Knowledge Layer` `T041–T046`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan validator teks Arab Al-Qur'an (`backend/app/islamic/quran_validator.py`), mengekspor simbol publik di `backend/app/islamic/__init__.py`, dan menambahkan unit test pada `backend/tests/test_quran_validator.py`.

---

## Objective

Melengkapi `backend/app/islamic/verifier.py` dengan validator ketat teks Arab Al-Qur'an (`backend/app/islamic/quran_validator.py`):

1. `QuranValidationIssue(code, message, severity)` dan `QuranValidationReport(surah_number, ayah_number, valid, normalized_arabic, sha256, issues, canonical_match)`.
2. Validasi karakter yang diizinkan (`ARABIC_ALLOWED_CHAR_CHECK`): hanya mengizinkan blok Unicode Arab (`0600–06FF`, `0750–077F`, `08A0–08FF`, `FB50–FDFF`, `FE70–FEFF`), spasi tunggal/whitespace non-newline, serta *verse-end ornament* (`\u06dd`) beserta angka akhirnya bila ada; menolak huruf Latin, injeksi tag HTML/angle brackets, angka campuran di tengah ayat, dan karakter kontrol terlarang.
3. `validate_arabic_quran_text(surah_number, ayah_number, text_arabic, *, expected_sha256=None, corpus=None) -> QuranValidationReport` yang melakukan pemeriksaan kunci ayat, NFC & atomicity (`verifier.py`), kemurnian skrip Arab, verifikasi SHA-256 opsional, dan pencocokan kanonikal 1-ke-1 dengan `corpus.get_verse(surah_number, ayah_number).text_uthmani` (melaporkan `canonical_mismatch` bila berbeda walau 1 harakat/huruf).
4. `verify_exact_quran_quote(corpus, surah_number, ayah_number, quoted_arabic)` dan `audit_quran_verses(corpus, verse_keys)`.

## Acceptance criteria

- [x] Ayat kanonikal dari `IslamicCorpus` (misalnya `1:1`, `2:168`, `2:255`) lulus validasi (`valid=True`, `canonical_match=True`).
- [x] Perubahan satu huruf/harakat ditolak dengan kode isu `canonical_mismatch` (`valid=False`, `canonical_match=False`).
- [x] Campuran huruf Latin, markup HTML (`<tag>`), karakter kontrol terlarang (`U+200B`), dan referensi multi-baris ditolak (`valid=False`).
- [x] `backend/tests/test_quran_validator.py` dan seluruh `test_islamic_*.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_quran_validator.py tests/test_islamic_*.py -v`: **42/42 OK** (5.991s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/islamic tests/test_quran_validator.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — NFC normalization, script purity check, SHA-256 integrity, dan canonical matching bekerja presisi.
- [x] Regression — seluruh `test_islamic_*.py` tetap hijau.
- [x] Architecture consistency — menggunakan `verifier.py` dan `IslamicCorpus` tanpa duplikasi logika.
- [x] Documentation consistency — `T041` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
