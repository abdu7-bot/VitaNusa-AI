# IS001 — Islamic Core Foundation v1 (Architecture & Anti-Halusinasi Spec)

**Priority:** P1
**Class:** `DOC`
**State:** DONE
**Dependency:** T001, T002
**Owner:** Antigravity CLI (AGY)
**Reviewer:** self-review untuk kelas `DOC` (`.agents/AGENTS.md` §2) — **PASS** (2026-12-01)
**Claimed at:** 2026-12-01T09:58:00Z
**Claimed files:** `docs/architecture/islamic-core-v1.md`, `tasks/active/IS001-islamic-core-foundation.md`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`
**Approval:** not required by `.agents/AGENTS.md` §5.1 for `DOC`; diminta langsung oleh pemilik repository pada sesi 2026-12-01. Tidak ada kategori `CODE`, `TOOL`, `TEST`, `CONFIG`, `CI`, atau `DEPLOY` yang disentuh.
**Commit:** committed on `main` (`IS001`)

---

## Objective

Menyusun spesifikasi arsitektur inti Lapisan Al-Qur'an & Hadits Terverifikasi v1 (`docs/architecture/islamic-core-v1.md`) agar pembangunan fitur keislaman VitaNusa AI memiliki:

1. Invarian teknis anti-penyelewengan Al-Qur'an dan Hadits (larangan generasi wahyu oleh LLM, atomisitas ayat, pemisahan wahyu vs terjemahan vs tafsir/ikhtilaf vs sintesis AI, fail-closed saat rujukan belum ada).
2. Skema database SQLite read-only terpadu (`M1`–`M3`) yang siap menampung teks Utsmani verbatim, terjemahan terpisah, analisa kata/akar kata/*sharf*/*nahwu*, tafsir klasik, *Asbabun Nuzul*, hadits terkurasi beserta derajatnya, serta penanda *ijma'*/*ikhtilaf*.
3. Peta pembangunan bertingkat (`M1`–`M5`), audit kepatuhan lisensi sumber hulu (Tanzil, Kemenag RI, Quranic Arabic Corpus GNU GPL), kontrak Post-LLM Dalil Guard pada `backend/app/llm/guard.py`, dan pecahan task implementasi (`IS002`–`IS006`).

---

## Batas yang ditegakkan

Task ini strictly kelas `DOC`:

- Hanya membuat 2 berkas baru pada scope:
  1. `docs/architecture/islamic-core-v1.md`
  2. `tasks/active/IS001-islamic-core-foundation.md`
- **Tidak mengubah `tasks/TODO.md`** karena berkas tersebut sedang diklaim dan memiliki perubahan lokal belum ter-commit pada task `T004` (`tasks/active/T004-checkpoint-and-rollback.md`); mengubahnya akan melanggar aturan anti-tabrakan pada `.agents/RULES.md`. Pendaftaran baris `IS001` di `tasks/TODO.md` dicatat sebagai follow-up setelah `T004` melepas claim atas `tasks/TODO.md`.
- Tidak menyentuh production code (`backend/app/`, frontend, HTML/JS, service worker, Firebase/Firestore rules), `scripts/`, workflow CI `.github/workflows/`, manifest dependency, `.agents/*`, maupun secondary copy `/home/vita/VitaNusa-AI`.
- Tidak menyisipkan teks ayat Al-Qur'an atau matan hadits karangan dari memori ke dalam dokumen; rujukan ayat hanya menyebut anchor yang sudah ada di `docs/vitanusa-constitution.md` §3.

---

## Class: kenapa `DOC`

Seluruh perubahan dalam task ini hanya menghasilkan dua dokumen spesifikasi dan catatan task di `docs/architecture/` dan `tasks/active/`. Tidak ada kode aplikasi, test executable, script non-runtime, konfigurasi, CI, atau deployment yang dibuat atau diubah. Sesuai `.agents/AGENTS.md` §2 dan §5.1, task kelas `DOC` tidak memerlukan human approval tertulis pra-edit dan memperbolehkan self-review dengan checklist `.agents/WORKFLOW.md` §7.

---

## Deliverable

| Deliverable | Isi | Berkas |
|---|---|---|
| Spesifikasi Arsitektur Islamic Core v1 | Invarian anti-penyelewengan, peta M1–M5, DDL SQLite M1–M3, kepatuhan lisensi hulu, kontrak Post-LLM Dalil Guard, kontrak `AskResponse`, pecahan `IS002`–`IS006` | `docs/architecture/islamic-core-v1.md` |
| Task Record `IS001` | Scope, batas anti-tabrakan, validasi, checklist review `DOC`, dan template human approval untuk `IS002` | `tasks/active/IS001-islamic-core-foundation.md` |

---

## Acceptance criteria

- [x] Dokumen arsitektur `docs/architecture/islamic-core-v1.md` dibuat dengan invarian mutlak anti-penyelewengan Al-Qur'an & Hadits.
- [x] Skema SQLite read-only (`M1`–`M3`) mencakup pemisahan teks Arab verbatim, terjemahan terpisah, analisa kata/akar kata/morfologi, tafsir, hadits dengan derajat & pentahqiq, serta *ijma'* vs *ikhtilaf*.
- [x] Kepatuhan lisensi sumber hulu (termasuk gerbang audit GNU GPL untuk Quranic Arabic Corpus sebelum M2) terdokumentasi jelas.
- [x] Kontrak Post-LLM Dalil Guard dan integrasi backward-compatible ke `/ask` terdokumentasi jelas.
- [x] Hanya dua berkas dalam scope yang disentuh; `tasks/TODO.md`, `backend/app/`, frontend, `scripts/`, dan `.agents/*` tidak disentuh.
- [x] Seluruh validasi kelas `DOC` (`git status --short`, `git diff --check`, `scripts/check_agent_governance.py`, `scripts/check_suspicious_unicode.py` termasuk pengecekan berkas baru untracked) berhasil dijalankan di host dan lulus.
- [x] Perubahan di-commit dengan pesan yang menyebut task ID `IS001`.

---

## Safety & Anti-Penyelewengan Al-Qur'an

- Tidak ada teks ayat atau hadits yang dikarang atau diambil dari memori model.
- Dokumen menegaskan larangan mutlak LLM menghasilkan wahyu, larangan menggabungkan ayat berbeda (`QS. Al-Baqarah: 168` dan `172` sesuai `docs/vitanusa-constitution.md` §3), filter hadits keras (`shahih`/`hasan` terverifikasi manusia untuk rujukan utama v1), serta perilaku fail-closed bila dalil tidak ada di korpus.
- Tidak ada zero-width Unicode (`U+200B`, `U+200C`, `U+200D`, `U+2060`, `U+FEFF`) maupun bidi override control (`U+202A..U+202E`, `U+2066..U+2069`) yang disisipkan pada kedua berkas.

---

## Validasi

Validasi dijalankan di host (`/root/VitaNusa-AI`) atas perintah eksplisit pemilik repository setelah pembungkus sandbox standar mengalami `fork/exec /root/.local/bin/agy: operation not permitted.`:

- `python3 scripts/check_agent_governance.py` — **PASS** (`Agent governance check passed: 7 governance path(s) present, 57 contract item(s) declared.`)
- `python3 scripts/check_suspicious_unicode.py` — **PASS** (`Suspicious Unicode check passed: 576 tracked text file(s) inspected.`)
- Pemeriksaan langsung `scripts.check_suspicious_unicode.find_suspicious_characters` atas 10 berkas baru yang masih untracked (termasuk `docs/architecture/islamic-core-v1.md` dan `tasks/active/IS001-islamic-core-foundation.md`) — **PASS** (`Untracked Unicode check passed: 10 file(s) inspected.`)
- `git diff --check` — **PASS** (exit code 0, tidak ada whitespace error atau conflict marker)
- `git status --short` — **PASS** (hanya menampilkan perubahan lokal pra-eksisting `T004` + berkas baru `IS001`–`IS004` dan `backend/app/islamic/` + `backend/tests/test_islamic_*.py`; `tasks/TODO.md` dan production code lama tidak disentuh)

---

## Review (self-review `DOC` — `.agents/WORKFLOW.md` §7)

Self-review diperbolehkan untuk task kelas `DOC` (`.agents/AGENTS.md` §2):

1. **Scope — PASS.** Hanya dua berkas baru pada scope `IS001` (`docs/architecture/islamic-core-v1.md` dan `tasks/active/IS001-islamic-core-foundation.md`). `tasks/TODO.md` tidak disentuh untuk menghindari tabrakan dengan claim aktif `T004`. Tidak ada production code, script, test, CI, atau manifest yang diubah oleh `IS001`.
2. **Correctness — PASS.** Spesifikasi menjawab seluruh kebutuhan rancangan v1 (`M1`–`M5`), mengunci invarian anti-penyelewengan Al-Qur'an & Hadits, memisahkan 4 lapisan epistemik, mendefinisikan DDL SQLite read-only, mencatat kewajiban audit lisensi GNU GPL sebelum M2, mendefinisikan kontrak Post-LLM Dalil Guard, dan memecah `IS002`–`IS006`.
3. **Regression — N/A untuk runtime; PASS untuk governance.** `scripts/check_agent_governance.py` lulus (`7 governance path(s) present, 57 contract item(s) declared.`).
4. **Architecture consistency — PASS.** Selaras dengan `docs/vitanusa-constitution.md` (termasuk aturan QS. Al-Baqarah: 168 dan 172), `docs/vitanusa-master-architecture-2026.md`, `docs/hierarchy-system.md`, `ROADMAP.md`, dan kontrak `.agents/*`.
5. **Documentation consistency — PASS.** Seluruh status validasi dicatat sesuai output aktual host tanpa klaim palsu.
6. **Git diff — PASS.** `git diff --check` bersih (exit code 0), `check_suspicious_unicode.py` (576 tracked) dan inspeksi langsung 10 file untracked lulus dengan 0 temuan.

**Keputusan review saat ini:** **PASS (siap di-commit manusia dengan task ID `IS001`).**

---

## Follow-up & Human Approval Template untuk `IS002`

1. **Sinkronisasi `tasks/TODO.md`:** Setelah `T004` selesai dan melepas claim atas `tasks/TODO.md`, daftarkan `IS001` (dan antrean `IS002`–`IS006`) pada `tasks/TODO.md`.
2. **Mulai `IS002` (`CODE + TEST`):** Perubahan production code di `backend/app/islamic/` membutuhkan **scope eksplisit** dan **approval manusia tertulis** pada file task `IS002` sebelum berkas pertama disentuh (`.agents/AGENTS.md` §5.1). Pemilik repository dapat menyalin dan mengisi blok berikut saat siap memulai `IS002`:

```markdown
## Human approval record (IS002)

**Approval:** APPROVED / PENDING
**Approver:** <nama pemilik repository>
**Date/time:** <YYYY-MM-DDTHH:MM:SS+07:00>
**Approved files:**
- `backend/app/islamic/__init__.py`
- `backend/app/islamic/corpus.py`
- `backend/app/islamic/verifier.py`
- `backend/tests/test_islamic_corpus.py`
- `backend/tests/test_islamic_verifier.py`
**Approved objective:** Implementasi loader SQLite read-only M1 (korpus Al-Qur'an verbatim + terjemahan terpisah + manifest SHA-256) dan verifier keutuhan ayat/fail-closed tanpa mengubah perilaku endpoint `/ask` yang sudah ada.
```
