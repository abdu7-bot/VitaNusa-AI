# IS005 — Arabic Morphology, Word-by-Word, Roots & Search (M2)

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P1
**Class:** `DOC + TOOL + CODE + TEST`
**Dependency:** `IS001`, `IS002`, `IS003`, `IS004`, `IS004B`
**Claimed at:** 2026-12-01T14:04:00Z
**Claimed files:** `docs/architecture/islamic-m2-license-audit.md`, `scripts/build_islamic_corpus.py`, `backend/app/islamic/corpus.py`, `backend/app/islamic/__init__.py`, `backend/tests/test_islamic_corpus.py`, `tests/governance/test_build_islamic_corpus.py`, `tasks/active/IS005-arabic-morphology-and-roots.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik repository (otorisasi eksplisit pada sesi 2026-12-01T20:59:16+07:00: "selesai kan semua nya sekarang.pastikan tidak ada eror dan uji kemampuan nya.jangan sampai salah.kerjakan langsung di main.jangan berhenti sebelum pekerjaan nya beres")
**Date/time:** 2026-12-01T20:59:16+07:00
**Approved files/objective:**
- `docs/architecture/islamic-m2-license-audit.md`
- `scripts/build_islamic_corpus.py`
- `backend/app/islamic/corpus.py`
- `backend/app/islamic/__init__.py`
- `backend/tests/test_islamic_corpus.py`
- `tests/governance/test_build_islamic_corpus.py`
- `tasks/active/IS005-arabic-morphology-and-roots.md`
Objective: Audit lisensi GNU GPL Quranic Arabic Corpus v0.4, implementasi dekoder Buckwalter-ke-Arab + parser morfologi di builder, serta method read-only M2 pada `IslamicCorpus` (`get_verse_morphology`, `find_by_root`, `search_translations`, `list_surahs`, `get_sources_manifest`) beserta unit test lengkap.

---

## Acceptance criteria

- [x] Dokumen audit lisensi `docs/architecture/islamic-m2-license-audit.md` tersedia dan dicatat di `sources_manifest`.
- [x] `scripts/build_islamic_corpus.py` mendukung `--fetch-morphology` / `--morphology-file`, mendekode Buckwalter menjadi aksara Arab akurat, mengisi `quran_word_morphology`, dan memperbaiki 3 temuan `LOW` dari `IS004B`.
- [x] `IslamicCorpus` menyediakan `list_surahs`, `get_sources_manifest`, `get_verse_morphology`, `find_by_root`, dan `search_translations` (FTS5 terverifikasi `verse_sha256`) secara read-only.
- [x] Seluruh test lama dan test baru `IS005` lulus serta diverifikasi oleh reviewer independen terpisah (`PASS`).
- [x] Commit tunggal dengan task ID `IS005` tercatat pada `main`.

---

## Validasi & Outcome log

- **Catatan pemisahan commit M2/M3:** Karena `scripts/build_islamic_corpus.py`, `backend/app/islamic/corpus.py`, `backend/app/islamic/__init__.py`, dan `tests/governance/test_build_islamic_corpus.py` memuat implementasi M2 (`IS005`) sekaligus M3 (`IS006`), file bersama tersebut di-commit pada commit `IS005` sementara `retriever.py`, `schemas.py`, `responses.py`, `main.py`, dan `test_islamic_m2_m3_api.py` di-commit pada `IS006`.
- `python3 scripts/build_islamic_corpus.py --fetch-tanzil --fetch-morphology --fetch-hadith --output-dir backend/data/islamic --verified-by "owner-authorized-full-m1-m2-m3"`: `Islamic corpus build passed: surahs=114 verses=6236 words=77429 hadiths=11747 sqlite_sha256=d57a1c2cffe9d1046c82fd97bfc49e138e1d93b015038eb1cef17b62340bc80b`.
- `python3 -m unittest tests/governance/test_build_islamic_corpus.py -v`: Ran 7 tests in 1.660s OK.
- `/root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py' -v` (di `backend/`): Ran 372 tests in 15.472s OK (termasuk `test_islamic_corpus.py`, `test_islamic_verifier.py`, `test_islamic_ask_integration.py`, `test_islamic_m2_m3_api.py`). Also hardened `lemma_arabic` & `root_arabic` di `scripts/build_islamic_corpus.py` dengan `_reject_forbidden_controls`.
- Live endpoint & morphology probe (`/islamic/quran/1/1`, `/islamic/quran/root/سمو`, `/islamic/quran/search?q=halal`, `/islamic/sources`, `/islamic/surahs`): semua HTTP 200 (114 surah, 4 kata di QS 1:1, akar `سمو` = 30 entri, pencarian `halal` = 10 entri).
- Governance & Unicode checks (`check_agent_governance.py`, `check_suspicious_unicode.py`, untracked Unicode check via `find_suspicious_characters`, `git diff --check`): lulus tanpa temuan.
- Reviewer independen (`531d228d`, `research`): **`PASS`** (zero `HIGH`/`MEDIUM` findings). Status `DONE` untuk commit di `main`.
