# T057 — Contextual semantic verification

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T056
**Owner:** Antigravity
**Claimed at:** 2026-12-04T05:40:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/semantics.py`, `backend/tests/test_arabic_semantics.py`, `tasks/active/T057-arabic-contextual-semantics.md`, `tasks/audit/T057.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan verifikasi semantik kontekstual kata Arab dalam ayat Al-Qur'an di `backend/app/arabic/semantics.py`, mengekspor simbol di `backend/app/arabic/__init__.py`, dan menambahkan unit test pada `backend/tests/test_arabic_semantics.py`.

---

## Objective

Memverifikasi klaim arti kata Arab secara kontekstual terhadap morfologi ayat, kamus akar kata (`T056`), dan terjemahan resmi Kemenag RI pada `backend/app/arabic/semantics.py`:

1. `SemanticVerificationResult(term_arabic, root_arabic, verse_key, contextual_supported, matched_translation_excerpt, lexicon_meanings, warnings, provenance)`.
2. `verify_contextual_semantics(corpus, *, surah_number, ayah_number, term_arabic, claimed_meaning_id) -> SemanticVerificationResult`:
   - Menemukan kata dalam `corpus.get_verse_morphology(surah_number, ayah_number)` melalui pencocokan normalisasi skrip (fallback ke `lookup_word_lemma_root` dengan peringatan bila kata tidak muncul di ayat tersebut).
   - Mengambil `lookup_arabic_dictionary(root, corpus=corpus)` serta terjemahan ayat `corpus.get_verse(surah_number, ayah_number)`.
   - Memeriksa dukungan semantik antar token bermakna (`len >= 3`, di luar stopword umum Indonesia) antara `claimed_meaning_id` dengan makna leksikon dan teks terjemahan resmi; menandai klaim tanpa dukungan kontekstual sebagai `contextual_supported=False` disertai catatan peringatan jelas.

## Acceptance criteria

- [x] Klaim makna yang cocok dengan konteks ayat & kamus (`1:1`, `"ٱلرَّحِيمِ"`, `"Maha Penyayang"`) menghasilkan `contextual_supported=True`.
- [x] Klaim makna yang tidak sesuai konteks (`1:1`, `"ٱلرَّحِيمِ"`, `"obat kimia sintetis"`) ditolak (`contextual_supported=False`) disertai `warnings`.
- [x] `backend/tests/test_arabic_semantics.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_*.py -v`: **11/11 OK** (2.626s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/arabic tests/test_arabic_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — pencocokan term ayat, dukungan leksikon + terjemahan, dan deteksi klaim menyimpang akurat.
- [x] Regression — seluruh unit test Arabic tetap hijau.
- [x] Architecture consistency — memanfaatkan `dictionary.py`, `lemma_root.py`, `normalizer.py`, dan `corpus.py`.
- [x] Documentation consistency — `T057` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
