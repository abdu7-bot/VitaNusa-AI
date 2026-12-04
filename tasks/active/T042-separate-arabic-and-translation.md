# T042 — Pisahkan teks Arab dan terjemahan

**Priority:** P4
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T041
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:12:00Z
**Claimed files:** `backend/app/islamic/__init__.py`, `backend/app/islamic/text_separation.py`, `backend/tests/test_islamic_text_separation.py`, `tasks/active/T042-separate-arabic-and-translation.md`, `tasks/audit/T042.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P4 — Islamic Knowledge Layer` `T041–T046`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan pemisahan tegas lapisan teks Arab primer dan terjemahan non-wahyu di `backend/app/islamic/text_separation.py`, mengekspor simbol publik di `backend/app/islamic/__init__.py`, dan menambahkan unit test pada `backend/tests/test_islamic_text_separation.py`.

---

## Objective

Menjamin di layer aplikasi bahwa teks Arab sumber primer (Al-Qur'an dan matan hadits) tidak pernah bercampur dengan terjemahan atau komentar, serta terjemahan selalu diberi label eksplisit non-wahyu:

1. `TextSeparationError(ValueError)` dan dataclass `ArabicPrimaryLayer`, `TranslationLayer`, `SeparatedVersePayload`, `SeparatedHadithPayload`.
2. `assert_strict_script_separation(arabic_text, translation_text)` — menolak huruf Latin di `arabic_text`, menolak terjemahan kosong, dan menolak teks Arab penuh tanpa terjemahan Latin/Indonesia yang ditaruh sebagai isi terjemahan.
3. `separate_verse_layers(verse: VerifiedVerse) -> SeparatedVersePayload` dan `separate_hadith_layers(hadith: VerifiedHadith) -> SeparatedHadithPayload` dengan `is_primary_revelation=False` wajib pada setiap `TranslationLayer`.
4. `format_separated_verse_markdown(payload: SeparatedVersePayload) -> str` dengan blok terpisah `Teks Arab (Sumber Primer)` dan `Terjemahan (Bukan Teks Wahyu Asli)`.

## Acceptance criteria

- [x] `separate_verse_layers` dan `separate_hadith_layers` memisahkan teks Arab primer dan terjemahan dari `IslamicCorpus` nyata.
- [x] Setiap `TranslationLayer` memiliki `is_primary_revelation == False`.
- [x] Percampuran huruf Latin ke dalam teks Arab atau teks Arab-saja sebagai terjemahan ditolak dengan `TextSeparationError`.
- [x] `format_separated_verse_markdown` menampilkan kedua blok secara jelas dan terpisah.
- [x] `backend/tests/test_islamic_text_separation.py` dan `test_islamic_*.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_islamic_text_separation.py tests/test_quran_validator.py tests/test_islamic_*.py -v`: **46/46 OK** (6.794s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/islamic tests/test_islamic_text_separation.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — penjagaan pemisahan skrip, pemetaan `VerifiedVerse`/`VerifiedHadith`, dan format Markdown teruji.
- [x] Regression — seluruh suite Islamic tetap hijau.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3–4 dan `T040`–`T041`.
- [x] Documentation consistency — `T042` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
