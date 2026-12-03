# T077 — Ancient-tech evidence classification tool (framework + schema + validator)

**Priority:** P3
**Class:** `TOOL + DOC + TEST`
**State:** DONE
**Dependency:** T076
**Owner:** Kilo
**Claimed at:** 2026-12-03T01:22:00Z
**Claimed files:** `tasks/active/T077-ancient-tech-tool.md`, `research/ancient-tech/classification-framework.md`, `research/ancient-tech/schema.json`, `research/ancient-tech/sample-entries.json`, `scripts/validate_ancient_tech.py`, `tasks/audit/T077.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-03T01:21:00Z
**Approval basis:** Permintaan alat klasifikasi bukti untuk jurnal teknologi kuno.
**Approved files/objective:** Framework + skema + validator + contoh.

---

## Objective

Membangun alat untuk mengklasifikasikan klaim teknologi kuno berdasarkan **kualitas bukti** (bukan narasi):

- `research/ancient-tech/classification-framework.md`: tier bukti (physical > textual > secondary > claim_only), kategori fungsi/peradaban, alur kerja, pemisahan fakta vs narasi.
- `research/ancient-tech/schema.json`: JSON Schema draft-07 untuk entri.
- `scripts/validate_ancient_tech.py`: validator stdlib (tier = bukti tertinggi; claim_only wajib low & bukan fact; deteksi duplikat id).
- `research/ancient-tech/sample-entries.json`: contoh jujur (Antikythera=physical/fact, Abbasid=textual/hypothesis, Fihrist=textual/fact, narasi penindasan=claim_only/unverified_narrative).

## Batas jujur

- Narasi "disembunyikan/penindasan" diberi label `unverified_narrative`, tidak diperlakukan sebagai fakta.
- Validator tidak membuktikan/menyangkal konspirasi; hanya menilai bukti.

## Acceptance criteria

- [x] Framework + schema + validator + contoh.
- [x] Validator PASS pada contoh, FAIL pada entri salah.
- [x] py_compile OK.

## Validasi & Outcome log

- py_compile OK; validator sample PASS (4), negative FAIL (3) exit 1.

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T077.jsonl` terverifikasi + terikat git.