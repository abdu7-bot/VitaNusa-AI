# T044 — Implementasikan metadata tafsir dan sumber ulama

**Priority:** P4
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T043
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:25:00Z
**Claimed files:** `backend/app/islamic/__init__.py`, `backend/app/islamic/tafsir_metadata.py`, `backend/tests/test_tafsir_metadata.py`, `tasks/active/T044-tafsir-scholar-metadata.md`, `tasks/audit/T044.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P4 — Islamic Knowledge Layer` `T041–T046`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan kontrak metadata kitab tafsir dan sumber ulama di `backend/app/islamic/tafsir_metadata.py`, mengekspor simbol publik di `backend/app/islamic/__init__.py`, serta menambahkan unit test pada `backend/tests/test_tafsir_metadata.py`.

---

## Objective

Menyediakan registri dan validator metadata kitab tafsir & sumber ulama pada `backend/app/islamic/tafsir_metadata.py`:

1. `VALID_TAFSIR_METHODOLOGIES = frozenset({"bil_matsur", "bir_rayi", "lughawi", "fiqhi", "tematik", "tahlili", "ijmali"})`.
2. `TafsirSourceMetadata(source_id, book_title, scholar_name, era_hijri, methodology, language, madhhab_affiliation, verification_status, verified_by, notes="")` dengan validasi ketat pada `__post_init__` (wajib metodologi sah, `verified_by` terisi bila status `verified`/`reviewed`, serta field identitas wajib tidak kosong).
3. `CANONICAL_TAFSIR_REGISTRY: dict[str, TafsirSourceMetadata]` untuk kitab rujukan utama (`tafsir_ibn_kathir`, `tafsir_at_tabari`, `tafsir_al_qurtubi`, `tafsir_as_sadi`, `tafsir_al_jalalayn`, `tafsir_kemenag_ri`).
4. `resolve_tafsir_metadata(source_id_or_title)` dan `validate_tafsir_entry_metadata(entry: VerifiedTafsirEntry) -> tuple[bool, tuple[str, ...]]`.

## Acceptance criteria

- [x] `TafsirSourceMetadata` menolak metodologi tidak dikenal dan status `verified`/`reviewed` tanpa peninjau terverifikasi.
- [x] `resolve_tafsir_metadata` menemukan entri baik lewat `source_id` maupun judul kitab/nama ulama.
- [x] `validate_tafsir_entry_metadata` memvalidasi entri `VerifiedTafsirEntry` sah serta menolak rentang ayat tidak valid atau field kosong.
- [x] `backend/tests/test_tafsir_metadata.py` dan suite Islamic lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest tests/test_tafsir_metadata.py tests/test_quran_validator.py tests/test_islamic_text_separation.py -v`: **8/8 OK** (1.397s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app/islamic tests/test_tafsir_metadata.py`: PASS.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — validasi metadata kitab tafsir, lookup, dan audit `VerifiedTafsirEntry` teruji.
- [x] Regression — seluruh suite Islamic tetap hijau.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §3 dan `T040`–`T043`.
- [x] Documentation consistency — `T044` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
