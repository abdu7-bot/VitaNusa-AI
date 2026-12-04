# T050 — Unicode/script normalization

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T046
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:48:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/normalizer.py`, `backend/tests/test_arabic_normalizer.py`, `tasks/active/T050-arabic-unicode-normalization.md`, `tasks/audit/T050.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Membuat paket `backend/app/arabic/` dan mengimplementasikan modul normalisasi Unicode/skrip Arab (`backend/app/arabic/normalizer.py`, `backend/app/arabic/__init__.py`) beserta unit test (`backend/tests/test_arabic_normalizer.py`).

---

## Objective

Mengimplementasikan mesin normalisasi Unicode & skrip Arab deterministik di `backend/app/arabic/normalizer.py`:

1. `ArabicNormalizationResult(original, nfc, without_tatweel, without_diacritics, search_key, removed_diacritics_count)`.
2. `normalize_arabic_script(text, *, strip_diacritics=False, normalize_alef=True, normalize_yaa=True, normalize_taa_marbuta=False, strip_tatweel=True)`:
   - Menolak/memvalidasi kontrol terlarang melalui `FORBIDDEN_CONTROL_CODEPOINTS` (mengangkat `ValueError` bila ditemukan karakter kontrol tersembunyi seperti `U+200B`, BOM, atau bidi override).
   - Menerapkan NFC canonicalization (`unicodedata.normalize("NFC", text)`).
   - Menghapus tatweel (`\u0640`), menormalkan variasi Alif (`أ`, `إ`, `آ`, `ٱ` -> `ا`), Alif Maqsurah (`ى` -> `ي`), serta opsional Ta Marbuthah (`ة` -> `ه`).
   - Menghitung dan menghapus diakritik harakat/tasykil (`U+064B–U+065F`, `U+0670`, `U+06D6–U+06ED`) sesuai flag `strip_diacritics`, sekaligus menghasilkan `search_key` bersih untuk pencocokan pencarian leksikal.

## Acceptance criteria

- [x] `normalize_arabic_script` melakukan NFC, penghapusan tatweel, normalisasi bentuk Alif/Ya/Ta Marbuthah, dan penghapusan diakritik secara presisi.
- [x] `FORBIDDEN_CONTROL_CODEPOINTS` (`U+200B`, dsb.) ditolak dengan `ValueError`.
- [x] `removed_diacritics_count` dan `search_key` akurat pada ayat Arab berharakat nyata (mis. `بِسْمِ ٱللَّهِ`).
- [x] `backend/tests/test_arabic_normalizer.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_normalizer.py -v`: **2/2 OK** (0.001s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/arabic tests/test_arabic_normalizer.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — perilaku normalisasi NFC, tatweel, harakat, huruf varian, dan kontrol terlarang teruji.
- [x] Regression — seluruh unit test tetap hijau.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3–4 dan `verifier.py`.
- [x] Documentation consistency — `T050` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
