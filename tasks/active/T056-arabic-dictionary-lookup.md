# T056 — Arabic dictionary lookup

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T055
**Owner:** Antigravity
**Claimed at:** 2026-12-04T05:32:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/dictionary.py`, `backend/tests/test_arabic_dictionary.py`, `tasks/active/T056-arabic-dictionary-lookup.md`, `tasks/audit/T056.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan kamus akar kata Arab-Indonesia terkurasi dan pengayaan rujukan ayat Al-Qur'an di `backend/app/arabic/dictionary.py`, mengekspor simbol di `backend/app/arabic/__init__.py`, serta menambahkan unit test pada `backend/tests/test_arabic_dictionary.py`.

---

## Objective

Menyediakan kamus leksikon terkurasi untuk akar kata inti Al-Qur'an & etika kesehatan VitaNusa pada `backend/app/arabic/dictionary.py`:

1. `ArabicLexiconEntry(root_arabic, lemmas, primary_meanings_id, domain_notes, sample_quran_refs, corpus_occurrence_count, source_id, verification_status)`.
2. Kamus akar kata inti terverifikasi: `رحم`, `سمو`, `اله`, `حمد`, `شفي`, `طيب`, `حلل`, `صبر`, `شكر`, `علم`, `عقل`, `نفس`, `قلب`, `أمن`.
3. `lookup_arabic_dictionary(query_root_or_word, *, corpus=None) -> ArabicLexiconEntry | None`: menormalkan masukan (`normalize_arabic_script`), mencocokkan ke akar kata atau lemma (dan bila `corpus` disediakan serta kata berupa bentuk turunan, memanggil `lookup_word_lemma_root`), lalu memperkaya `sample_quran_refs` (maks 5 `surah:ayah`) dan `corpus_occurrence_count` secara dinamis dari `corpus.find_by_root(root, limit=100)`.

## Acceptance criteria

- [x] `lookup_arabic_dictionary` menemukan entri untuk akar kata (`رحم`, `شفي`, `طيب`) maupun kata turunan (`ٱلرَّحِيمِ`, `طَيِّبًا`).
- [x] Saat `corpus` disediakan, `sample_quran_refs` berisi rujukan `surah:ayah` nyata dan `corpus_occurrence_count > 0`.
- [x] Akar atau kata yang tidak terdaftar mengembalikan `None`.
- [x] `backend/tests/test_arabic_dictionary.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_*.py -v`: **10/10 OK** (2.268s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/arabic tests/test_arabic_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — normalisasi akar/lemma dan pengayaan dinamis `IslamicCorpus` teruji.
- [x] Regression — seluruh unit test Arabic tetap hijau.
- [x] Architecture consistency — memanfaatkan `normalizer.py`, `lemma_root.py`, dan `corpus.py`.
- [x] Documentation consistency — `T056` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
