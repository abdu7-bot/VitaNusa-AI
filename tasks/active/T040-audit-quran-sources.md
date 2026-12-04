# T040 — Audit sumber Al-Qur'an yang digunakan

**Priority:** P4
**Class:** `DOC`
**State:** DONE
**Dependency:** —
**Owner:** Antigravity
**Claimed at:** 2026-12-04T03:58:00Z
**Claimed files:** `docs/architecture/quran-sources-audit.md`, `tasks/active/T040-audit-quran-sources.md`, `tasks/audit/T040.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Objective

Melakukan audit menyeluruh terhadap sumber Al-Qur'an, terjemahan, morfologi kata, SHA-256 pinning, lisensi, dan celah validasi yang digunakan oleh `backend/data/islamic/islamic_core.sqlite` dan `backend/app/islamic/`, serta mendokumentasikannya pada `docs/architecture/quran-sources-audit.md` sebagai acuan langsung implementasi `T041`–`T046`.

## Acceptance criteria

- [x] Audit merujuk angka terverifikasi langsung dari `backend/data/islamic/manifest.json`, `docs/architecture/islamic-source-pins.json`, `docs/architecture/islamic-m2-license-audit.md`, dan kueri read-only SQLite `islamic_core.sqlite`.
- [x] Seluruh sumber Al-Qur'an (`tanzil_uthmani`, `tanzil_simple_clean`, `tanzil_id_indonesian`, `tanzil_metadata`, `quranic_arabic_corpus`) tercatat dengan hash SHA-256, status lisensi, dan pemisahan Arab/terjemahan.
- [x] Celah teknis untuk `T041` (validasi skrip/kanonikal), `T042` (pemisahan lapisan Arab vs terjemahan), dan `T044`–`T046` (tafsir & taksonomi ulama) terdokumentasi jelas.
- [x] Governance, unicode, dan `task_state_parser.py --strict` lulus tanpa error.

## Validasi & Outcome log

- Kueri *read-only* `backend/data/islamic/islamic_core.sqlite`: `surahs=114`, `quran_verses=6236` (`tanzil-uthmani`), `quran_translations=6236` (`tanzil-kemenag-id`), `quran_word_morphology=77429` (`quranic-arabic-corpus-v0.4`), `tafsir_entries=0`, `scholarly_positions=0`.
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict && git diff --check`: PASS (0 error).

## Review checklist

- [x] Scope — hanya menyentuh file yang terdaftar di `Claimed files`.
- [x] Accuracy — seluruh angka, digest SHA-256, dan nama sumber sesuai hasil kueri SQLite & file manifest aktual.
- [x] Governance — `check_agent_governance.py`, `check_suspicious_unicode.py`, `task_state_parser.py --strict`, dan `git diff --check` lulus.
- [x] Self-review PASS sesuai aturan kelas `DOC` (`independent-reviewer-antigravity`).
