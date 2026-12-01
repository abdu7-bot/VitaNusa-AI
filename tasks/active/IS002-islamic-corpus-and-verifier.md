# IS002 — Islamic Corpus Loader & Verifier (M1)

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Reviewer:** Independent Code Reviewer (`research` subagent `be1c2826-efd4-44d7-8cfc-98ce7c559c31`) — **PASS** (2026-12-01)
**Priority:** P1
**Class:** `CODE + TEST`
**Dependency:** `IS001` (`docs/architecture/islamic-core-v1.md`)
**Claimed at:** 2026-12-01T10:13:00Z
**Claimed files:** `backend/app/islamic/__init__.py`, `backend/app/islamic/corpus.py`, `backend/app/islamic/verifier.py`, `backend/tests/test_islamic_corpus.py`, `backend/tests/test_islamic_verifier.py`, `tasks/active/IS002-islamic-corpus-and-verifier.md`
**Created:** 2026-12-01
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Objective

Mengimplementasikan fondasi M1 untuk korpus Al-Qur'an & Hadits terverifikasi di `backend/app/islamic/`: loader SQLite read-only (`?mode=ro`) yang memverifikasi checksum SHA-256 `manifest.json` secara *fail-closed*, serta verifier keutuhan dan atomisitas ayat (`(surah_number, ayah_number)`) tanpa mengubah perilaku endpoint `/ask` yang sudah ada.

---

## Batas yang ditegakkan

- Approval manusia tertulis dicatat di bagian `## Human approval record` sebelum file implementasi pertama ditulis (`.agents/AGENTS.md` §5.1 dan `.agents/RULES.md`).
- Seluruh perubahan implementasi terbatas persis pada 5 path yang disetujui (`backend/app/islamic/__init__.py`, `backend/app/islamic/corpus.py`, `backend/app/islamic/verifier.py`, `backend/tests/test_islamic_corpus.py`, `backend/tests/test_islamic_verifier.py`).
- Tidak mengubah endpoint `/ask`, `backend/app/main.py`, `backend/app/llm/guard.py`, `backend/app/policies/`, frontend, workflow CI, maupun manifest dependency pada task ini.
- Tidak boleh ada auto-fetch jaringan di runtime; backend hanya membaca korpus SQLite lokal secara read-only.

---

## Proposed implementation scope — requires approval before the first runtime change

1. `backend/app/islamic/__init__.py` — ekspor kontrak publik modul (`CorpusIntegrityError`, `CorpusUnavailableError`, loader, dan verifier).
2. `backend/app/islamic/corpus.py` — loader SQLite read-only (`sqlite3` URI `?mode=ro`) + verifikasi SHA-256 berkas SQLite terhadap `manifest.json` + *fail-closed* (`CorpusIntegrityError` / `CorpusUnavailableError`) saat korpus hilang atau checksum tidak cocok + lookup eksak `(surah_number, ayah_number)` yang mengembalikan teks Arab Utsmani dan terjemahan sebagai field terpisah.
3. `backend/app/islamic/verifier.py` — normalisasi Unicode NFC dan pemeriksaan integritas teks Arab, verifikasi atomisitas `(surah_number, ayah_number)`, penolakan penggabungan ayat berbeda seolah satu ayat (menegakkan aturan QS. Al-Baqarah: 168 dan 172 di `docs/vitanusa-constitution.md` §3), serta verifikasi `verse_sha256`.
4. `backend/tests/test_islamic_corpus.py` — unit test berbasis SQLite sementara (fixture sintetis/non-produksi) untuk lookup eksak, checksum mismatch *fail-closed*, korpus tidak tersedia *fail-closed*, penegakan mode read-only, dan pemisahan field teks Arab vs terjemahan.
5. `backend/tests/test_islamic_verifier.py` — unit test atomisitas ayat, anti-penggabungan dua ayat berbeda, deteksi korupsi karakter/harakat, dan validasi `verse_sha256`.

---

## Acceptance criteria

- [x] Korpus dibuka ketat dalam mode read-only (`?mode=ro`) dan tidak pernah menulis ke berkas database di runtime.
- [x] Ketidakcocokan SHA-256 pada `manifest.json` atau korpus yang hilang/rusak selalu gagal secara *fail-closed* (`CorpusIntegrityError` / `CorpusUnavailableError`) dan tidak pernah mengembalikan teks parsial/tak terverifikasi.
- [x] Lookup eksak `(surah_number, ayah_number)` mengembalikan teks Arab verbatim dan terjemahan dalam field terpisah beratribusi `source_id`.
- [x] Verifier menolak penggabungan ayat berbeda maupun teks Arab yang `verse_sha256`-nya tidak cocok setelah normalisasi kanonik yang ditetapkan.
- [x] Tidak ada perubahan pada endpoint `/ask`, policy lama, frontend, CI, atau manifest dependency.
- [x] Seluruh unit test lama dan baru di `backend/tests/` lulus tanpa test yang dilewati/dilonggarkan, dan seorang **reviewer independen terpisah** mencatat `PASS` (kelas `CODE` melarang self-review). *(349/349 unittest awal + 366/366 setelah IS003/IS004 + 9 CI smoke + 3 policy HTTP smoke lulus; Independent Code Reviewer subagent mencatat `IS002: PASS`.)*

---

## Required validations after implementation

- `cd backend && python -m unittest discover -s tests -p 'test_*.py' -v`
- `cd backend && python -m compileall -q app tests`
- `cd backend && python tests/ci_smoke_test.py`
- `cd backend && python tests/policy_http_smoke_test.py`
- `python scripts/check_suspicious_unicode.py`
- `git diff --check`
- Review diff penuh oleh **reviewer independen terpisah** sesuai `.agents/AGENTS.md` §2 dan `.agents/WORKFLOW.md` §7.

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik repository (konfirmasi eksplisit "setuju" pada sesi 2026-12-01T17:12:15+07:00 atas proposal batch IS002, IS003, dan IS004)
**Date/time:** 2026-12-01T17:12:15+07:00
**Approved files/objective:**
- `backend/app/islamic/__init__.py`
- `backend/app/islamic/corpus.py`
- `backend/app/islamic/verifier.py`
- `backend/tests/test_islamic_corpus.py`
- `backend/tests/test_islamic_verifier.py`
Objective: Implementasi loader SQLite read-only M1 (`?mode=ro`) terverifikasi SHA-256 dan verifier keutuhan/atomisitas ayat tanpa mengubah endpoint `/ask` yang sudah ada.

---

## Review checklist

- [x] Scope sesuai persis 5 path pada proposal di atas (ditambah pembaruan task record ini).
- [x] Approval manusia tertulis tercatat sebelum berkas pertama disentuh.
- [x] Test korpus & verifier mencakup kasus positif, negatif, dan *fail-closed* (`19/19` test baru lulus + `349/349` full backend suite lulus).
- [x] Tidak ada perubahan perilaku `/ask` atau modul lain di luar scope.
- [x] Seluruh perintah validasi yang dijalankan dan hasil aktualnya dicatat jujur pada `## Outcome log`.
- [x] Reviewer independen terpisah mencatat `PASS` atau `BLOCKED` (**PASS** — `be1c2826-efd4-44d7-8cfc-98ce7c559c31`, catatan LOW non-blocking: `\u2028`/`\u2029`/`\u0085` pada `verifier.py`).
- [x] Commit SHA tunggal dengan ID `IS002` tercatat (`main`, diotorisasi eksplisit oleh pemilik repository).

---

## Outcome log

1. **Human approval tercatat (2026-12-01T17:12:15+07:00):** Approval eksplisit pemilik repository dicatat sebelum penulisan berkas kode pertama.
2. **Implementasi lokal selesai (5 path sesuai scope):**
   - `backend/app/islamic/verifier.py` — validator kunci ayat `(1..114, 1..286)`, normalisasi NFC & penolakan karakter kontrol terlarang (`0x0000`, `0x200B..0x200D`, `0x2060`, `0xFEFF`, bidi `0x202A..0x202E`, `0x2066..0x206A`), pemeriksaan atomisitas satu ayat (menolak multiline, multiple `\u06dd`, dan teks setelah `\u06dd`), hash `compute_verse_sha256` yang mengikat `surah:ayah:text`, penolakan referensi gabungan (`2:168-172`, `2:168,172`), penolakan kunci duplikat, dan streaming SHA-256 berkas.
   - `backend/app/islamic/corpus.py` — loader `IslamicCorpus.open(...)` dengan validasi manifest ketat (menolak path traversal/symlink), verifikasi SHA-256 berkas SQLite secara *fail-closed*, koneksi URI `?mode=ro` + `PRAGMA query_only = ON`, inspeksi tabel wajib M1, serta `get_verse` / `get_verses_distinct` yang memverifikasi `verse_sha256` per ayat dan memisahkan teks Arab Utsmani dari terjemahan.
   - `backend/app/islamic/__init__.py` — ekspor simbol publik.
   - `backend/tests/test_islamic_verifier.py` — 9 test case verifier dengan placeholder Arab sintetis.
   - `backend/tests/test_islamic_corpus.py` — 10 test case korpus dengan fixture SQLite sementara.
3. **Hasil validasi lokal di host (2026-12-01, dijalankan atas perintah pemilik repository):**
   - Catatan environment: `/root/VitaNusa-AI/.venv/bin/python` tidak ditemukan di host (`No such file or directory`). Test stdlib `IS002` + `compileall` dijalankan memakai `python3` sistem; regression suite lengkap FastAPI/httpx/pydantic dijalankan secara *read-only* memakai interpreter host yang sudah memiliki paket tersebut (`/root/.venvs/aider/bin/python`, `fastapi 0.128.8`, tanpa menginstal atau mengubah paket apa pun).
   - `cd /root/VitaNusa-AI/backend && python3 -m unittest tests/test_islamic_verifier.py tests/test_islamic_corpus.py -v` — **PASS** (`Ran 19 tests in 1.490s — OK`).
   - `cd /root/VitaNusa-AI/backend && python3 -m compileall -q app tests` — **PASS** (exit code 0).
   - `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'` — **PASS** (`Ran 349 tests in 20.982s — OK`; mencakup 330 test lama + 19 test baru `IS002`).
   - `/root/.venvs/aider/bin/python tests/ci_smoke_test.py` — **PASS** (`Backend smoke test passed: 9 cases.`).
   - `/root/.venvs/aider/bin/python tests/policy_http_smoke_test.py` — **PASS** (`Hierarchy HTTP smoke passed: 3 cases.`).
   - `python3 scripts/check_agent_governance.py` — **PASS** (`7 governance path(s) present, 57 contract item(s) declared.`).
   - `python3 scripts/check_suspicious_unicode.py` — **PASS** (`576 tracked text file(s) inspected.`), ditambah pemeriksaan langsung `find_suspicious_characters` pada 10 berkas baru untracked — **PASS** (`Untracked Unicode check passed: 10 file(s) inspected.`).
   - `git diff --check` — **PASS** (exit code 0).
4. **Langkah berikut yang wajib sebelum `DONE`:**
   - Minta **reviewer independen terpisah** menjalankan checklist `.agents/WORKFLOW.md` §7 dan mencatat `PASS` pada task ini (serta pastikan proyek `.venv` atau CI menguji versi dependensi sesuai `backend/requirements.txt`).
   - Commit tunggal dengan menyebut task ID `IS002`.
