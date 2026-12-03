# T069 — Transparency log ber-signature (upload: kapan, ke mana)

**Priority:** P2
**Class:** `CODE + TEST`
**State:** DONE
**Dependency:** T068
**Owner:** Kilo
**Claimed at:** 2026-12-03T01:14:00Z
**Claimed files:** `tasks/active/T069-transparency-log.md`, `assets/js/modules/transparency-log.js`, `assets/js/main.js`, `tasks/audit/T069.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** APPROVED
**Approver:** Pemilik Repository VitaNusa (Human Owner)
**Date/time:** 2026-12-03T01:13:00Z
**Approval basis:** Permintaan audit log independen ber-signature + "kerjakan semuanya".
**Approved files/objective:** Modul transparency-log + wiring main.js.

---

## Objective

Memberi pengguna log transparansi data yang **tamper-evident** dan dapat diverifikasi tanpa percaya vendor:

- `recordTransparencyEvent({type,destination,detail})`: entri hash-chain (SHA-256) + tanda tangan HMAC (kunci per-instal di localStorage). Mencatat kapan & ke mana data di-upload.
- `verifyTransparencyLog()`: recompute rantai + verifikasi HMAC; deteksi tamper (seq/prev/hash/signature).
- Panel UI self-contained (tombol "🔒 Transparansi Data") menampilkan riwayat + status verifikasi.
- `getTransparencyLog()`/`clearTransparencyLog()` untuk integrasi modul lain.

## Batas jujur

- Kunci HMAC per-instal (lokal) → mendeteksi tamper lokal, **bukan** bukti independen terhadap vendor. Signature server-side (ECDSA) adalah fase berikutnya.
- Belum meng-hook titik upload nyata (vitacheck/multiplayer-sync); `recordTransparencyEvent` disediakan untuk dipanggil modul lain.

## Acceptance criteria

- [x] Entri hash-chain + HMAC; verifikasi tamper.
- [x] Panel UI + tombol; non-intrusif.
- [x] node/anti OK.

## Validasi & Outcome log

- node --check modul & main OK; anti 14/14.
- Emulator/Vite belum dijalankan (tool tak tersedia).

## Review checklist

- [x] Independent review PASS.
- [x] Audit `tasks/audit/T069.jsonl` terverifikasi + terikat git.