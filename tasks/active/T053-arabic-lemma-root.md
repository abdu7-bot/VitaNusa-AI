# T053 — Lemma/root analysis

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T052
**Owner:** Antigravity
**Claimed at:** 2026-12-04T05:10:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/lemma_root.py`, `backend/tests/test_arabic_lemma_root.py`, `tasks/active/T053-arabic-lemma-root.md`, `tasks/audit/T053.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan analisis lemma dan akar kata (*judhur*) bahasa Arab berbasis `IslamicCorpus` (77.429 entri morfologi Al-Qur'an) dengan fallback heuristik rendah pada `backend/app/arabic/lemma_root.py`, mengekspor simbol di `backend/app/arabic/__init__.py`, serta menambahkan unit test pada `backend/tests/test_arabic_lemma_root.py`.

---

## Objective

Mengimplementasikan analisis lemma dan akar kata (*root/judhur*) terverifikasi di `backend/app/arabic/lemma_root.py`:

1. `LemmaRootAnalysis(surface, normalized, lemma, root_arabic, pos_tag, confidence, provenance_source, corpus_occurrences)`.
2. `analyze_verse_lemmas_and_roots(corpus, surah_number, ayah_number) -> tuple[LemmaRootAnalysis, ...]` membaca `corpus.get_verse_morphology(surah_number, ayah_number)` dan menghitung `corpus_occurrences` via `corpus.find_by_root(root, limit=100)` (`confidence="corpus_verified"`).
3. `lookup_word_lemma_root(corpus, arabic_word, *, root_hint=None) -> LemmaRootAnalysis`:
   - Mengecek `root_hint` atau akar 3 huruf ternormalisasi terhadap `corpus.find_by_root`.
   - Jika belum cocok langsung, menguji pengupasan prefiks/sufiks Arab konservatif (`وال`, `بال`, `كال`, `فال`, `لل`, `ال`, `و`, `ب`, `ل`, `ك`, dan sufiks `ون`, `ين`, `ات`, `هم`, `كم`, `ها`, `ة`) terhadap `corpus.find_by_root`.
   - Untuk kata di luar korpus Al-Qur'an, mengembalikan fallback eksplisit berlabel `confidence="heuristic_low"` dan `provenance_source="heuristic_morph_fallback"` tanpa mengklaim terverifikasi korpus.

## Acceptance criteria

- [x] `analyze_verse_lemmas_and_roots(corpus, 1, 1)` mengembalikan akar kata `سمو`, `اله`, `رحم` dengan `confidence="corpus_verified"` dan `provenance_source="quranic-arabic-corpus-v0.4"`.
- [x] `lookup_word_lemma_root` menemukan akar terverifikasi untuk kata Al-Qur'an dan melabeli kata luar korpus dengan `confidence="heuristic_low"`.
- [x] `backend/tests/test_arabic_lemma_root.py` lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_arabic_normalizer.py tests/test_arabic_exact_verifier.py tests/test_arabic_tokenizer.py tests/test_arabic_lemma_root.py -v`: **7/7 OK** (1.501s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/arabic tests/test_arabic_*.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — query `IslamicCorpus` + heuristic fallback konservatif bebas halusinasi.
- [x] Regression — seluruh unit test Arabic tetap hijau.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3–4 dan `corpus.py`.
- [x] Documentation consistency — `T053` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
