# VN-SEC-004 — Security & Structural Debt Register

**Priority:** P0
**Class:** `DOC` (dokumentasi; tidak menyentuh production code)
**State:** DONE
**Dependency:** VN-RECOVERY-003
**Owner:** Kilo (menyelesaikan atas perintah owner; register butuh multi-party untuk implementasi D-xx)
**Created:** 2026-12-02T10:05:00Z
**Claimed files:** `tasks/active/VN-SEC-004-security-debt.md`, `tasks/TODO.md`

---

## Tujuan

Mencatat setiap item keamanan/struktural yang **ditunda** dari VN-RECOVERY-003 sebagai utang aktif, dengan tenggat, biaya, dan syarat penutupan yang tidak dapat dilakukan oleh satu pihak.

## Prinsip (usulan, butuh ADR + approval manusia)

1. Tidak ada satu agen/manusia yang boleh menjadi satu-satunya penutup utang.
2. Penulis rules ≠ reviewer rules ≠ deployer rules.
3. Setiap "di luar scope" wajib punya debt entry + tenggat + konsekuensi otomatis.
4. Audit rules/CI/identity masuk rantai hash yang di-mirror ke luar kendali satu pihak.
5. Ukur dari hasil struktural, bukan kerapian laporan.

---

## Debt Register

| ID | Item | Risiko | Prioritas | Kompleksitas | Syarat penutupan | Tenggat |
|----|------|--------|-----------|-------------|-----------------|---------|
| D-01 | Rate-limit di rules (`getAfter/getBefore` + cap/jam) | Biaya Firestore meledak bila salah; butuh model biaya | P1 | L | CODE+TEST task + model biaya + review independen | 14 hari |
| D-02 | Atribusi sesi (session-signed, monotonic sequence, anti-replay) | Replay/identity theft lolos 5 lapis | P1 | L | CODE+TEST + ADR + multi-party | 30 hari |
| D-03 | Sole-writer Cloud Function (pisah baca/tulis) | Malware client tulis palsu | P1 | XL | ADR + CODE + DEPLOY approval | 45 hari |
| D-04 | Drift-detector rules↔git + mirror tiap deploy | Rules diubah via Console tanpa jejak | P0 | M | TOOL+CI task + multi-party | 14 hari |
| D-05 | Pemetaan jalur keluar data (notifikasi/webhook) | Metadata bocor ke pihak ketiga | P2 | M | DOC audit + review | 30 hari |
| D-06 | Pisahkan kewenangan (dual-control signoff) | Single point of failure | P0 | M | ADR + approval manusia | 14 hari |
| D-07 | `jamaah` member create chicken-egg + `memberIds` update saat join | Join pertama gagal; jamaah diikuti tak muncul | P1 | M | CODE+TEST + review | 21 hari |
| D-08 | XSS innerHTML (halaqah/jamaah/pact/mentorship) | XSS dari data Firestore | P1 | L | CODE+TEST + sanitizer | 30 hari |
| D-09 | Timestamp/payload mismatch Pact/Jamaah vs rules | Create gagal | P1 | M | CODE+TEST + review | 21 hari |
| D-10 | Mentorship create path + `action_type` wiring + `initHalaqah` routing | Fitur non-fungsional | P2 | L | CODE+TEST + ADR | 45 hari |

## Aturan penutupan

- Setiap D-xx **wajib** dibuka sebagai task CODE/TEST/ADR terpisah dengan claimed files + approval tertulis.
- Penutup debt **tidak boleh** pihak yang menulisnya (dual-control).
- Lewat tenggat → eskalasi otomatis ke TODO sebagai BLOCKED + notifikasi.

## Catatan

- File ini DOC; tidak mengubah production. Implementasi tiap D-xx butuh task baru + approval.
- Pembuatan debt register ini tidak mengurangi risiko; ia hanya membuat risiko terlihat dan bertanggal.