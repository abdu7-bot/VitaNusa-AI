# T046 — Implementasikan conflict detection antar sumber

**Priority:** P4
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T045
**Owner:** Antigravity
**Claimed at:** 2026-12-04T04:40:00Z
**Claimed files:** `backend/app/islamic/__init__.py`, `backend/app/islamic/conflict_detector.py`, `backend/tests/test_islamic_conflict_detector.py`, `tasks/active/T046-islamic-conflict-detection.md`, `tasks/audit/T046.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-04T03:18:00Z
**Approval basis:** Persetujuan eksplisit pemilik repository untuk menyelesaikan seluruh roadmap aplikasi (`P4 — Islamic Knowledge Layer` `T041–T046`) tanpa berhenti sebelum selesai.
**Approved files/objective:** Mengimplementasikan deteksi konflik lintas sumber (ayat Al-Qur'an, matan/derajat hadits, dan klaim epistemik ulama) di `backend/app/islamic/conflict_detector.py`, mengekspor simbol publik di `backend/app/islamic/__init__.py`, serta menambahkan unit test pada `backend/tests/test_islamic_conflict_detector.py`.

---

## Objective

Membangun mesin deteksi konflik lintas sumber di `backend/app/islamic/conflict_detector.py` untuk mencegah jawaban berbasis data bertentangan:

1. `SourceConflict(conflict_type, severity, entity_key, description, involved_sources)` dengan `conflict_type` dalam `{"text_mismatch", "grade_conflict", "epistemic_conflict", "ruling_divergence"}` dan `severity` dalam `{"blocking", "warning", "informational"}`.
2. `ConflictReport(conflicts, has_blocking_conflicts, checked_items)`.
3. `detect_verse_conflicts(verses)` — mendeteksi perbedaan `text_uthmani` NFC atau `verse_sha256` untuk pasangan `(surah_number, ayah_number)` yang sama (`blocking` `text_mismatch`).
4. `detect_hadith_conflicts(hadiths)` — mendeteksi perbedaan `matan_arabic` (`blocking` `text_mismatch`) serta perbedaan derajat `grade` antar `grader_source` pada `(collection, hadith_number)` yang sama (`blocking` bila `shahih` vs `maudhu`/`dhaif` kontradiktif ekstrem atau `warning` untuk variasi sah seperti `shahih` vs `hasan`).
5. `detect_scholarly_conflicts(positions)` — mendeteksi kontradiksi `ijma` vs `ikhtilaf` pada topik yang sama (`blocking` `epistemic_conflict`), serta perbedaan pandangan non-ijma pada topik sama (`informational` `ruling_divergence`).
6. `run_conflict_detection(*, verses=(), hadiths=(), positions=()) -> ConflictReport`.

## Acceptance criteria

- [x] Keempat kelas konflik (`text_mismatch`, `grade_conflict`, `epistemic_conflict`, `ruling_divergence`) terdeteksi akurat dengan tingkat keparahan sesuai kontrak.
- [x] Sumber konsisten menghasilkan `ConflictReport` bersih (`conflicts=()`, `has_blocking_conflicts=False`).
- [x] `backend/tests/test_islamic_conflict_detector.py` dan seluruh regression suite backend + smoke test lulus 100%.

## Validasi & Outcome log

- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m unittest discover -s tests -p 'test_*.py'`: **413/413 OK** (18.312s).
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python -m compileall -q app tests`: PASS.
- `cd /root/VitaNusa-AI/backend && /root/.venvs/aider/bin/python tests/ci_smoke_test.py && /root/.venvs/aider/bin/python tests/policy_http_smoke_test.py`: PASS (`9/9` + `3/3`).
- `python3 scripts/check_agent_governance.py && python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` dan memiliki human approval tertulis sebelum edit.
- [x] Correctness — deteksi konflik ayat, hadits, dan posisi ulama bekerja deterministik.
- [x] Regression — seluruh unit test backend dan smoke test lulus.
- [x] Architecture consistency — menyelesaikan fase `P4 — Islamic Knowledge Layer` selaras `ROADMAP.md` §3–4.
- [x] Documentation consistency — `T046` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
