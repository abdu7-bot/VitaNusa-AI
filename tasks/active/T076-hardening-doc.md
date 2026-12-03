# T076 — Dokumen hardening hardware & OS privasi

**Priority:** P3
**Class:** `DOC`
**State:** DONE
**Dependency:** T069
**Owner:** Kilo
**Claimed at:** 2026-12-03T01:15:00Z
**Claimed files:** `tasks/active/T076-hardening-doc.md`, `docs/vitanusa-hardware-privacy-hardening.md`, `tasks/audit/T076.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-03T01:13:00Z
**Approval basis:** "Kerjakan semuanya" — dokumentasikan hardening.
**Approved files/objective:** Dokumen baru di docs/.

---

## Objective

Menulis checklist hardening privasi yang jujur (fakta vs spekulasi):

- Model ancaman (fakta vs narasi tak terverifikasi).
- Hardware kill switch fisik (Coreboot no-blob, saklar mikro, LED hard-wired).
- OS minimal (Alpine/musl, no-DMA, audit lsusb/dmesg).
- Software-only (Tails/Qubes live USB, blacklist uvcvideo/snd-usb-audio, udev deny, PipeWire null sink).
- Deteksi kebocoran metadata (timing/size, DNS/SNI, beaconing).
- Batas jujur + rujukan verifikasi.

## Acceptance criteria

- [x] Dokumen ada & memisahkan fakta vs spekulasi.
- [x] Checklist dapat diverifikasi.

## Validasi & Outcome log

- Dokumen markdown; tidak ada kode.

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T076.jsonl` terverifikasi + terikat git.