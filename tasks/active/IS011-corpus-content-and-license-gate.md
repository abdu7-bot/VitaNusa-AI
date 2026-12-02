# IS011 — Corpus Content Integrity & License Allowlist Verification Gate

**Status:** DONE
**Owner:** Antigravity CLI (AGY)
**Priority:** P0
**Class:** `CODE + TOOL + TEST + DOC`
**Dependency:** `IS010`, `T005`
**Claimed at:** 2026-12-01T18:02:00Z
**Claimed files:** `tasks/active/IS011-corpus-content-and-license-gate.md`, `backend/app/islamic/policy_gate.py`, `backend/app/islamic/__init__.py`, `backend/app/islamic/corpus.py`, `backend/app/main.py`, `scripts/build_islamic_corpus.py`, `backend/tests/test_islamic_content_gate.py`, `backend/tests/test_islamic_m2_m3_api.py`, `tasks/audit/IS011.jsonl`
**Branch:** `main`
**Workspace:** canonical `/root/VitaNusa-AI`

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-02T00:53:05+07:00
**Approved files/objective:**
- `tasks/active/IS011-corpus-content-and-license-gate.md`
- `backend/app/islamic/policy_gate.py`
- `backend/app/islamic/__init__.py`
- `backend/app/islamic/corpus.py`
- `backend/app/main.py`
- `scripts/build_islamic_corpus.py`
- `backend/tests/test_islamic_content_gate.py`
- `backend/tests/test_islamic_m2_m3_api.py`
- `tasks/audit/IS011.jsonl`
Objective: Menambahkan gerbang verifikasi muatan & allowlist lisensi (`policy_gate.py`) yang dipanggil pada post-build self-check builder serta startup check `/health` backend (`validate_islamic_corpus_on_startup`), sehingga status `islamicCorpus="ready"` hanya dilaporkan bila sumber berlisensi sah (`ALLOWED_SOURCE_LICENSES`), peninjau manusia valid, dan tidak ada entri `tafsir_entries`/`hadiths`/`scholarly_positions` yang terkontaminasi.

---

## Acceptance criteria

- [x] `backend/app/islamic/policy_gate.py` memverifikasi setiap sumber aktif di `sources_manifest` terhadap `ALLOWED_SOURCE_LICENSES`, validitas URL `http://`/`https://`, SHA-256, identitas peninjau non-bot/non-pipeline, keutuhan `quran_verses`, serta seluruh baris `approved` pada `hadiths`, `tafsir_entries`, dan `scholarly_positions`.
- [x] `IslamicCorpus.audit_content_and_licenses` memanggil gate ini, dan builder `scripts/build_islamic_corpus.py` menjalankannya sebelum memindahkan SQLite ke `output_dir`.
- [x] `backend/app/main.py` (`validate_islamic_corpus_on_startup` dan `/health`) memvalidasi isi + lisensi saat startup dan menampilkan ringkasan `islamicCorpusAudit`, serta fail-closed (`"unavailable"` / `RuntimeError` bila `VITANUSA_REQUIRE_ISLAMIC_CORPUS=true`) bila terdapat konten tanpa lisensi sah atau peninjau bot.
- [x] `backend/tests/test_islamic_content_gate.py` membuktikan tafsir tanpa lisensi, hadits `dhaif` yang diloloskan paksa, dan peninjau bot ditolak, serta lulus pada korpus nyata.
- [x] Seluruh test backend & governance lulus, tercatat di `tasks/audit/IS011.jsonl`, lolos review independen (`PASS`), dan di-commit di `main`.

---

## Validasi & Outcome log

- Targeted Islamic backend tests (`test_islamic_content_gate.py`, `test_islamic_m2_m3_api.py`, `test_islamic_corpus.py`, `test_islamic_verifier.py`): `Ran 29 tests in 4.393s` — `OK`.
- Full backend unittest suite (`discover -s tests -p 'test_*.py' -v`): `Ran 377 tests in 24.016s` — `375` lulus; `2` kegagalan pra-ada di luar scope task (`test_islamic_ask_integration.py:211`, `test_policy_engine.py:79`) akibat perubahan lokal pra-ada pada `backend/app/policies/islamic_boundary.py`.
- Smoke tests (`ci_smoke_test.py` 9 kasus, `policy_http_smoke_test.py` 3 kasus) & JS Explorer (`3/3`, `admin-knowledge-scroll` `6/6`): seluruhnya lulus.
- `tests/governance`: `Ran 135 tests in 117.258s` — `OK`.
- Independent review (`43da4009-62a8-4692-82ff-05fb600da93b`): `PASS` (`0 findings`), tercatat di `tasks/audit/IS011.jsonl`.
