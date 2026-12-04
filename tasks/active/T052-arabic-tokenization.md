# T052 — Tokenization

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T051
**Owner:** Antigravity
**Claimed at:** 2026-12-04T05:02:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/tokenizer.py`, `backend/tests/test_arabic_tokenizer.py`, `tasks/active/T052-arabic-tokenization.md`, `tasks/audit/T052.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan tokenizer teks Arab (`backend/app/arabic/tokenizer.py`), mengekspor simbol di `backend/app/arabic/__init__.py`, dan menambahkan unit test pada `backend/tests/test_arabic_tokenizer.py`.

---

## Objective

Mengimplementasikan pemecahan token kata Arab secara deterministik di `backend/app/arabic/tokenizer.py`:

1. `ArabicToken(index, surface, normalized, char_start, char_end, has_diacritics, is_quran_stop_mark)`.
2. `tokenize_arabic(text) -> tuple[ArabicToken, ...]` — melakukan normalisasi NFC, memisahkan kata Arab sambil membersihkan tanda baca tepi, menghitung offset `(char_start, char_end)` pada string NFC hasil, menandai `has_diacritics`, dan mengisolasi tanda waqaf/henti Al-Qur'an (`\u06D6–\u06DC`, `\u06DF–\u06E8`, `\u06EA–\u06ED`, `\u06DD`) sebagai `is_quran_stop_mark=True`.

## Acceptance criteria

- [x] `tokenize_arabic` memecah `1:1` (`بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ`) menjadi tepat 4 token kata Arab dengan `normalized` bersih.
- [x] Tanda baca Arab (`،` `؛` `؟` `«` `»` `.`) tidak menempel pada `surface`, dan tanda waqaf berdiri sendiri ditandai `is_quran_stop_mark=True`.
- [x] Offset `char_start` dan `char_end` cocok tepat dengan irisan string NFC.
- [x] `backend/tests/test_arabic_tokenizer.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_normalizer.py tests/test_arabic_exact_verifier.py tests/test_arabic_tokenizer.py -v`: **5/5 OK** (1.651s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/arabic tests/test_arabic_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — tokenisasi, offset, deteksi diakritik, dan tanda waqaf akurat.
- [x] Regression — seluruh unit test Arabic tetap hijau.
- [x] Architecture consistency — memanfaatkan `normalizer.py`.
- [x] Documentation consistency — `T052` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
