# T079 — Cosmic-law category (sunnatullah) + derived technologies

**Priority:** P3
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T078
**Owner:** Kilo
**Claimed at:** 2026-12-03T01:36:00Z
**Claimed files:** `tasks/active/T079-cosmic-laws.md`, `research/cosmic-laws/schema.json`, `research/cosmic-laws/entries.json`, `scripts/validate_cosmic_laws.py`, `tasks/audit/T079.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-03T01:35:00Z
**Approval basis:** Permintaan kategori hukum kosmik + teknologi yang bisa dicipta.
**Approved files/objective:** Kategori cosmic-laws + validator.

---

## Objective

Menambah kategori **hukum kosmik (sunnatullah)** ke alat riset, dengan pemisahan jujur:

- `research/cosmic-laws/schema.json`: field (surah, ayah, teks, terjemah, sunnatullahClaim, scienceStatus, evidence{textual,scientific}, derivedTech, factVsSpeculation, openQuestions).
- `research/cosmic-laws/entries.json`: 7 entri (ratq/fataq 21:30, perluasan 51:47, hidup dari air 21:30, orbit 36:38, asap bertahap 41:11, ukuran air 23:18, gulungan 21:104).
- `scripts/validate_cosmic_laws.py`: validator stdlib (enum scienceStatus/factVsSpeculation, evidence lists, derivedTech, openQuestions, duplikat id).

## Teknologi yang diturunkan (per entri)

- ratq/fataq → kosmologi komputasional, analisis CMB, survei redshift.
- perluasan → kosmologi presisi, riset energi gelap, kalibrasi jarak.
- hidup dari air → desalinasi, pemurnian, hidrologi, life support.
- orbit → mekanika orbit, GPS, konstelasi satelit.
- asap bertahap → model pembentukan tata surya, simulasi akresi.
- ukuran air → model iklim, pengukuran presipitasi, pertanian presisi.
- gulungan → termodinamika/entropi, ekonomi sirkular, rekayasa reset.

## Batas jujur

- Ayat = fakta tekstual. "Selaras sains" = interpretasi/hipotesis (bukan bukti).
- "Disembunyikan dari kurikulum / penguasa panik" = narasi tak terverifikasi, tidak dimasukkan sebagai fakta.

## Acceptance criteria

- [x] Schema + 7 entri + validator.
- [x] Validator PASS (7); JSON valid; py_compile OK.

## Validasi & Outcome log

- py_compile OK; validator PASS (7); JSON valid.

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T079.jsonl` terverifikasi + terikat git.