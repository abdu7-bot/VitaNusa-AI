# T078 — Enrich Antikythera entry (textual/secondary evidence + open questions)

**Priority:** P3
**Class:** `DATA + TOOL + TEST`
**State:** DONE
**Dependency:** T077
**Owner:** Kilo
**Claimed at:** 2026-12-03T01:30:00Z
**Claimed files:** `tasks/active/T078-antikythera-enrich.md`, `research/ancient-tech/sample-entries.json`, `research/ancient-tech/schema.json`, `scripts/validate_ancient_tech.py`, `tasks/audit/T078.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-03T01:29:00Z
**Approval basis:** "Langsung kerjakan" — perkaya entri + pertanyaan terbuka.
**Approved files/objective:** Entri Antikythera + schema/validator openQuestions.

---

## Objective

Memperkaya entri `antikythera` dengan bukti tekstual & sekunder yang dapat diverifikasi, serta menambah **pertanyaan terbuka jujur** (bukan narasi konspirasi):

- `evidence.textual`: inskripsi (CT/X-ray 2005), Freeth et al. Nature 2006/2008, UCL Scientific Reports 2021.
- `evidence.secondary`: replika fungsional (siklus Metonik/Saros/Callippik/Olympiad).
- `openQuestions`: jumlah gigi asli, rekonstruksi display planet depan, apakah one-off atau tradisi, lokasi pembuatan, transmisi pengetahuan.
- `schema.json`: `openQuestions` opsional (array).
- `validate_ancient_tech.py`: validasi `openQuestions` list bila ada.

## Batas jujur

- Pertanyaan terbuka = ketidakpastian ilmiah yang sah, bukan bukti penindasan.
- "Komputer analog" = deskripsi fungsional; fakta = artefak + fungsi astronomi tervalidasi.

## Acceptance criteria

- [x] Entri diperkaya (textual + secondary + openQuestions).
- [x] Schema/validator dukung openQuestions.
- [x] Validator PASS (4), JSON valid, py_compile OK.

## Validasi & Outcome log

- py_compile OK; validator PASS (4); JSON valid.

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T078.jsonl` terverifikasi + terikat git.