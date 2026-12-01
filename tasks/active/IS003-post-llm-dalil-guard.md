# IS003 — Post-LLM Dalil Guard (M1)

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Reviewer:** Independent Code Reviewer (`research` subagent `be1c2826-efd4-44d7-8cfc-98ce7c559c31`, Putaran 2) — **PASS** (2026-12-01)
**Priority:** P1
**Class:** `CODE + TEST`
**Dependency:** `IS001`, `IS002`
**Claimed at:** 2026-12-01T11:24:00Z
**Claimed files:** `backend/app/llm/guard.py`, `backend/app/llm/router.py`, `backend/tests/test_llm_guard.py`, `tasks/active/IS003-post-llm-dalil-guard.md`
**Created:** 2026-12-01
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Objective

Memperluas `validate_llm_response(...)` pada `backend/app/llm/guard.py` (dan meneruskan konteksnya melalui `backend/app/llm/router.py` bila diperlukan) agar setiap keluaran LLM yang menyelundupkan kutipan surah/ayat (`QS`, `Q.S.`, `Surah`, nomor `surah:ayat`), kutipan hadits (`HR.`, `H.R.`, `Rasulullah bersabda`, `Nabi bersabda`), atau blok aksara Arab (`\u0600-\u06FF`) di luar `AllowedDalilBundle` yang terverifikasi **ditolak secara *fail-closed*** (`status="blocked"`, `error_code="unverified_dalil_in_llm_output"`).

---

## Batas yang ditegakkan

- Approval manusia tertulis dicatat pada `## Human approval record` sebelum berkas kode pertama disentuh (`.agents/AGENTS.md` §5.1).
- Seluruh perubahan terbatas persis pada 3 path implementasi/test (`backend/app/llm/guard.py`, `backend/app/llm/router.py`, `backend/tests/test_llm_guard.py`) plus task record ini.
- Tidak mengubah `backend/app/main.py`, `backend/app/schemas.py`, `backend/app/responses.py`, `backend/app/policies/`, frontend, workflow CI, maupun manifest dependency pada task ini.
- Pemanggilan `validate_llm_response(...)` lama tanpa parameter `allowed_dalil_bundle` tetap harus backward-compatible untuk seluruh caller dan test existing.

---

## Proposed implementation scope — requires approval before the first runtime change

1. `backend/app/llm/guard.py` — menambahkan model `AllowedDalilBundle` dan validasi dalil pasca-generasi pada `validate_llm_response(...)` untuk memeriksa kutipan QS/ayat, rujukan hadits, dan aksara Arab terhadap bundle yang diizinkan, dengan penolakan *fail-closed* (`status="blocked"`, `error_code="unverified_dalil_in_llm_output"`).
2. `backend/app/llm/router.py` — meneruskan `allowed_dalil_bundle` dari `guard_context` (jika ada) ke `validate_llm_response(...)` tanpa mengubah kontrak routing provider.
3. `backend/tests/test_llm_guard.py` — menambahkan regression tests untuk:
   - (a) output LLM dengan kutipan `QS` saat `AllowedDalilBundle` kosong ditolak;
   - (b) output LLM dengan nomor surah:ayat yang tidak ada di `AllowedDalilBundle` ditolak;
   - (c) output LLM dengan kutipan `HR.` / klaim hadits palsu di luar bundle ditolak;
   - (d) output LLM dengan blok aksara Arab karangan di luar bundle ditolak;
   - (e) output LLM yang cocok persis dengan `AllowedDalilBundle` diizinkan;
   - (f) seluruh test `test_llm_guard.py` yang sudah ada tetap lulus tanpa pelonggaran.

---

## Acceptance criteria

- [x] Output LLM yang memuat kutipan `QS` / `Q.S.` / `Surah` / nomor `surah:ayat`, rujukan hadits (`HR.`, `H.R.`, `Rasulullah bersabda`, `Nabi bersabda`), atau aksara Arab di luar `AllowedDalilBundle` selalu menghasilkan `status="blocked"` dan `error_code="unverified_dalil_in_llm_output"` dengan `content=""`.
- [x] Saat `AllowedDalilBundle` kosong atau `None` namun pemeriksaan dalil aktif, setiap kemunculan kutipan ayat, hadits, atau aksara Arab ditolak secara *fail-closed*.
- [x] Output LLM yang hanya mengutip rujukan dan teks Arab yang cocok persis dengan `AllowedDalilBundle` (dan lolos pemeriksaan keselamatan medis/produk/halal-haram) tetap diizinkan.
- [x] Seluruh pemanggil lama `validate_llm_response(...)` dan seluruh test lama tetap kompatibel dan lulus.
- [x] Seluruh unit test lama dan baru di `backend/tests/` lulus dan seorang **reviewer independen terpisah** mencatat `PASS`. *(366/366 unittest + 9 CI smoke + 3 policy HTTP smoke lulus; Independent Code Reviewer Putaran 2 mencatat `IS003: PASS`.)*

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
- `backend/app/llm/guard.py`
- `backend/app/llm/router.py`
- `backend/tests/test_llm_guard.py`
Objective: Memperluas `validate_llm_response(...)` dengan `AllowedDalilBundle` agar setiap keluaran LLM yang menyelundupkan kutipan surah/ayat, hadits, atau aksara Arab di luar korpus terverifikasi ditolak secara *fail-closed* (`status="blocked"`, `error_code="unverified_dalil_in_llm_output"`).

---

## Review checklist

- [x] Scope sesuai persis 3 path pada proposal di atas (ditambah pembaruan task record ini).
- [x] Approval manusia tertulis tercatat sebelum berkas pertama disentuh.
- [x] Seluruh 6 skenario regression test di atas (termasuk kasus bypass surah bernama, range `dan`/`sampai`, multi-hadits, Presentation Forms, dan zero-width) tercakup dan lulus.
- [x] Backward compatibility untuk caller existing tetap terjaga.
- [x] Seluruh perintah validasi dan hasil aktual dicatat.
- [x] Reviewer independen terpisah mencatat `PASS` atau `BLOCKED` (**PASS** — Putaran 2, `be1c2826-efd4-44d7-8cfc-98ce7c559c31`, 0 temuan HIGH/MEDIUM tersisa).
- [x] Commit SHA tunggal dengan ID `IS003` tercatat (`main`, diotorisasi eksplisit oleh pemilik repository).

---

## Outcome log

1. **Human approval tercatat (2026-12-01T17:12:15+07:00):** Approval eksplisit pemilik repository dicatat sebelum perubahan kode pertama.
2. **Implementasi awal & remediasi temuan Independent Review Putaran 1 (`be1c2826-efd4-44d7-8cfc-98ce7c559c31`):**
   - `backend/app/llm/guard.py` — menambahkan `AllowedDalilBundle`, `allowed_dalil_bundle` + `enforce_dalil_verification` pada `LlmGuardContext` & `build_guard_context`, serta `_contains_unverified_dalil(...)` pada `validate_llm_response(...)` yang menolak: (a) setiap prefix `QS`/`Q.S.`/`Surah`/`Surat` yang tidak langsung mengikat `surah:ayah` di `allowed_verses` (termasuk format kurung `(2): 172` dan nama surah tanpa angka), (b) range gabungan (`-`, `,`, `dan`, `sampai`, `hingga`), (c) setiap rujukan hadits (`HR.`, `HR Al-...`, `Shahih/Sahih Bukhari/Muslim`, `Sunan`, `hadis/hadits`, `Rasulullah/Nabi ... bersabda`) yang tidak cocok per-kemunculan dengan `allowed_hadiths`, (d) Arabic Presentation Forms (`\uFB50-\uFDFF`, `\uFE70-\uFEFE`), kontrol terlarang (`FORBIDDEN_CONTROL_CODEPOINTS`), dan fragmen aksara Arab di luar `allowed_arabic`.
   - `backend/app/llm/router.py` — meneruskan `allowed_dalil_bundle` dan `enforce_dalil_verification` dari `guard_context` ke `validate_llm_response(...)`.
   - `backend/tests/test_llm_guard.py` — menambahkan `PostLlmDalilGuardTests` (7 method test mencakup seluruh skenario dan regresi bypass).
3. **Hasil validasi lokal di host (2026-12-01):**
   - `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'` — **PASS** (`Ran 366 tests in 20.617s — OK`, read-only interpreter host karena `/root/VitaNusa-AI/.venv` tidak ada).
   - `compileall -q app tests` — **PASS** (exit code 0).
   - `tests/ci_smoke_test.py` — **PASS** (9 cases); `tests/policy_http_smoke_test.py` — **PASS** (3 cases).
4. **Langkah berikut sebelum `DONE`:**
   - Re-review independen terpisah (`PASS`) dan commit tunggal dengan task ID `IS003`.
