# T058 — Confidence + provenance result

**Priority:** P5
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T057
**Owner:** Antigravity
**Claimed at:** 2026-12-04T05:48:00Z
**Claimed files:** `backend/app/arabic/__init__.py`, `backend/app/arabic/pipeline.py`, `backend/tests/test_arabic_pipeline.py`, `tasks/active/T058-arabic-confidence-provenance.md`, `tasks/audit/T058.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P5 — Arabic Verification` `T050–T058`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan pipeline verifikasi bahasa Arab terpadu dengan skor kepercayaan dan provenance sumber (`backend/app/arabic/pipeline.py`), mengekspor simbol di `backend/app/arabic/__init__.py`, serta menambahkan unit test pada `backend/tests/test_arabic_pipeline.py`.

---

## Objective

Menggabungkan seluruh subsistem verifikasi Arab `T050`–`T057` menjadi satu keluaran deterministik dengan skor kepercayaan (*confidence*) dan jejak sumber (*provenance*) di `backend/app/arabic/pipeline.py`:

1. `ArabicVerificationPipelineResult(input_text, verse_key, exact_verification, tokens, lemma_roots, sharf, nahwu, lexicon_hits, semantic_checks, confidence_score, confidence_level, provenance_sources, warnings, verified)`.
2. `run_arabic_verification_pipeline(corpus, *, text_arabic, surah_number=None, ayah_number=None, focus_term_arabic=None, claimed_meaning_id=None) -> ArabicVerificationPipelineResult`:
   - Menjalankan normalisasi & tokenisasi (`T050`, `T052`).
   - Menjalankan pencocokan Uthmani (`T051`) bila `(surah_number, ayah_number)` disediakan (`+0.40` untuk `exact_uthmani`, `+0.25` untuk `diacritic_insensitive_match`, `+0.0` + peringatan untuk `mismatch`).
   - Menjalankan analisis akar/lemma (`T053`), sharf (`T054`), nahwu (`T055`), dan leksikon (`T056`).
   - Menjalankan pemeriksaan semantik kontekstual (`T057`) bila `focus_term_arabic` dan `claimed_meaning_id` disediakan (`+0.15` bila didukung, `-0.25` + peringatan bila menyimpang).
   - Menormalkan `confidence_score` pada `[0.0, 1.0]`, memetakan ke `high (>= 0.85)`, `medium (>= 0.50)`, `low (< 0.50)`, serta mengisi `provenance_sources` tanpa duplikasi (`tanzil-uthmani`, `quranic-arabic-corpus-v0.4`, `vitanusa-curated-arabic-lexicon`, `tanzil-kemenag-id`).

## Acceptance criteria

- [x] Ayat kanonikal `1:1` menghasilkan `confidence_level="high"`, `verified=True`, dan daftar `provenance_sources` lengkap.
- [x] Ayat termodifikasi (`mismatch`) atau klaim makna menyimpang menurunkan skor & menyertakan `warnings`.
- [x] Potongan kata Arab mandiri tanpa `surah_number`/`ayah_number` tetap dianalisis tanpa crash.
- [x] `backend/tests/test_arabic_pipeline.py` dan seluruh regression suite backend + smoke test lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'`: **426/426 OK** (34.322s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app tests`: PASS.
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python tests/ci_smoke_test.py && /root/.venvs/aider/bin/python tests/policy_http_smoke_test.py`: PASS (`9/9` + `3/3`).
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — agregasi subsistem `T050`–`T057`, bobot skor, dan atribusi provenance akurat.
- [x] Regression — seluruh unit test backend dan smoke test lulus.
- [x] Architecture consistency — menyelesaikan fase `P5 — Arabic Verification` selaras `ROADMAP.md`.
- [x] Documentation consistency — `T058` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
