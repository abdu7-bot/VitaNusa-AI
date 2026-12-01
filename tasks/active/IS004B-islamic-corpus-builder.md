# IS004B — Deterministic Official Tanzil & Kemenag RI Corpus Builder

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Reviewer:** Independent Tool Reviewer (`research` subagent `bc4aa99b-dab8-455a-a36a-b1983ac123a1`) — **PASS** (2026-12-01)
**Priority:** P1
**Class:** `TOOL + TEST + DOC`
**Dependency:** `IS001`, `IS002`, `IS003`, `IS004`
**Claimed at:** 2026-12-01T12:52:00Z
**Claimed files:** `scripts/build_islamic_corpus.py`, `tests/governance/test_build_islamic_corpus.py`, `tasks/active/IS004B-islamic-corpus-builder.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`
**Approval:** Diotorisasi eksplisit oleh pemilik repository pada sesi 2026-12-01 ("silahkan lanjutkan dan hati hati.kerjakan langsung di main.jangan ragu ragu"). Tidak mengubah production code (`backend/app/`), `tasks/TODO.md`, CI, atau manifest dependency; output runtime `backend/data/islamic/` berada di dalam path `.gitignore` (`backend/data/`).

---

## Objective

Menyediakan perkakas deterministik non-runtime (`scripts/build_islamic_corpus.py`) untuk membangun database SQLite read-only M1 (`backend/data/islamic/islamic_core.sqlite` + `manifest.json`) dari sumber hulu resmi **Tanzil Project** (`uthmani`, `simple-clean`, `quran-data.xml`) dan **Terjemahan Kemenag RI** (`id.indonesian`) secara *fail-closed*, tanpa mengubah satu huruf pun teks Al-Qur'an, dengan SHA-256 per berkas sumber, SHA-256 per ayat (`verse_sha256`), serta FTS5 untuk terjemahan.

---

## Batas yang ditegakkan

- Kelas task adalah `TOOL + TEST + DOC` — tidak mengubah `backend/app/`, frontend, `tasks/TODO.md`, workflow CI, atau manifest dependency.
- Tidak meng-commit biner database `backend/data/islamic/` ke Git (sudah masuk `.gitignore` baris 10: `backend/data/`).
- Mode default bersifat ketat: wajib tepat **114 surah** dan **6.236 ayat**, menolak duplikat kunci, menolak ketidakcocokan jumlah/kunci antar berkas sumber, menolak karakter kontrol berbahaya (`FORBIDDEN_CONTROL_CODEPOINTS`), serta selalu memverifikasi hasil build melalui `IslamicCorpus.open(...)` sebelum menempatkan hasil ke direktori tujuan.
- Test di `tests/governance/test_build_islamic_corpus.py` berjalan 100% offline dengan fixture sintetis (tanpa memanggil jaringan dan tanpa mengarang ayat).

---

## Acceptance criteria

- [x] `scripts/build_islamic_corpus.py` mendukung `--source-dir` (offline) dan `--fetch-tanzil` (unduh resmi hulu), serta menghitung SHA-256 seluruh berkas sumber ke tabel `sources_manifest`.
- [x] Mode ketat default menolak input parsial (<114 surah / <6.236 ayat), duplikat kunci, ketidakcocokan kunci antar sumber, maupun karakter kontrol terlarang secara *fail-closed* tanpa meninggalkan berkas keluaran parsial.
- [x] Skema SQLite mencakup seluruh tabel M1–M3 sesuai `docs/architecture/islamic-core-v1.md` plus tabel FTS5 `quran_translations_fts`.
- [x] Hasil build M1 penuh (`114 surah`, `6.236 ayat`) di `backend/data/islamic/` lolos `IslamicCorpus.open(...)` dan verifikasi live `/ask` atas ayat nyata.
- [x] Seluruh unit test builder (`tests/governance/test_build_islamic_corpus.py`), full backend test suite (366+ test), governance/Unicode checks, dan `git diff --check` lulus.
- [x] Reviewer independen terpisah mencatat `PASS` (kelas `TOOL` melarang self-review per `.agents/AGENTS.md` §2).
- [x] Commit tunggal dengan task ID `IS004B` tercatat pada `main`.

---

## Validasi & Outcome log

1. **Unit test builder & compile (`python3`):**
   - `python3 -m unittest tests/governance/test_build_islamic_corpus.py -v` — **PASS** (`Ran 5 tests in 0.894s — OK`).
   - `python3 -m compileall -q scripts/build_islamic_corpus.py tests/governance/test_build_islamic_corpus.py` — **PASS** (`exit code 0`).
2. **Build korpus penuh M1 dari sumber resmi Tanzil (`--fetch-tanzil`):**
   - `python3 scripts/build_islamic_corpus.py --fetch-tanzil --output-dir backend/data/islamic --verified-by "owner-authorized-tanzil-m1"` — **PASS**:
     `Islamic corpus build passed: surahs=114 verses=6236 sqlite_sha256=4bb99a5a9029601e94ca10d6c78c0eff6be5b5cbbb973091b96c935e6f258f1f`
3. **Verifikasi live `/ask` terhadap `backend/data/islamic/` (tanpa override env):**
   - `Tunjukkan QS 1:1` -> `[LIVE PASS]` (`(1, 1)`, `Al-Faatiha`, `tanzil-uthmani + tanzil-kemenag-id`)
   - `Tunjukkan QS 2:168` -> `[LIVE PASS]` (`(2, 168)`, `Al-Baqara`)
   - `Bandingkan QS 2:168 dan QS 2:172` -> `[LIVE PASS]` (`[(2, 168), (2, 172)]`, `Al-Baqara`)
   - `Tunjukkan QS 114:6` -> `[LIVE PASS]` (`(114, 6)`, `An-Naas`)
4. **Full backend regression & governance checks:**
   - `cd backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'` — **PASS** (`Ran 366 tests in 14.175s — OK`).
   - `tests/ci_smoke_test.py` — **PASS** (9 cases); `tests/policy_http_smoke_test.py` — **PASS** (3 cases).
   - `python3 scripts/check_agent_governance.py` — **PASS** (`7 governance path(s) present, 57 contract item(s) declared.`).
   - `python3 scripts/check_suspicious_unicode.py` — **PASS** (`588 tracked text file(s) inspected.`) + pengecekan langsung 3 berkas `IS004B` (`IS004B Unicode check passed: 3 file(s) inspected.`).
   - `git diff --check` — **PASS** (`exit code 0`).
5. **Independent Review (`bc4aa99b-dab8-455a-a36a-b1983ac123a1`) — `IS004B: PASS`:**
   - Seluruh 6 item checklist `.agents/WORKFLOW.md` §7 lolos tanpa temuan HIGH/MEDIUM.
   - Catatan `LOW` non-blocking untuk follow-up bila disentuh di masa depan: pemindaian `DOCTYPE`/`ENTITY` penuh atas `xml_text.upper()`, pemeriksaan `.isascii()` pada digit kunci pipa, dan pembersihan `.tmp-*` lewat `try/finally`.
