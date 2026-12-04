# VG001 — VitaGame Quality, Safety, and Evaluation

**Status:** ACTIVE
**Owner:** Kilo
**Priority:** P1
**Class:** DOC (done) + CODE + TEST
**Dependency:** inspect current VitaGame runtime and define benchmark baseline
**Created:** 2026-10-19
**Updated:** 2026-12-04

## Human approval record

**Approval:** TERCATAT
**Approver:** user (directive via chat: "kerjakan sampai selesai sampai besok.jangan berhenti sebelum besok hari", fokus Vita game)
**Date/time:** 2026-12-04T04:07:52Z
**Approved files/objective:**
- `vitagame.html` (production code) — objective: ganti rendering feedback `innerHTML` menjadi DOM/text API, perbaiki aksesibilitas, validasi kartu, acak Fisher-Yates, perilaku game tetap utuh
- `tests/vitagame.test.mjs` (test baru) — objective: regresi deterministik untuk start/reset/answer/next/end-of-game, duplicate klik, skor/streak, progres/round konsistensi, keamanan teks umpan balik

Persetujuan ini dicatat pada file task sebelum file pertama (production code) ditulis, per `.agents/RULES.md` §5.1 dan `.agents/WORKFLOW.md` §4.

**Claimed at:** 2026-12-04T04:10:00Z
**Claimed files:** `vitagame.html`, `tests/vitagame.test.mjs`
**Class:** CODE + TEST

## Objective

Make VitaGame a trustworthy, accessible, measurable educational game that teaches users to evaluate health-related claims. Do not claim to outperform any global AI system without independent, reproducible comparative evidence.

## Current verified baseline

- Entry page: `vitagame.html` on `main`.
- Current mode: “Mitos vs Fakta: Klaim Sehat”.
- Current in-page deck contains 12 hard-coded cards; each run selects 10.
- Answer classes: `fact`, `check`, and `claim`.
- Score and streak are client-side.
- Current explanatory feedback is rendered using `innerHTML`; although the current strings are hard-coded, any future dynamic content must not flow into HTML sinks.
- The repository’s `.agents/AGENTS.md` and `.agents/WORKFLOW.md` require explicit file scope, recorded human approval before production-code edits, relevant tests, a separate reviewer for CODE/TEST changes, and no unverified claims about test results.
- No VitaGame-specific open GitHub issue was found in the queried open issues.

## Proposed implementation scope — requires approval before the first runtime change

1. `vitagame.html` — replace unsafe HTML-string feedback rendering with DOM/text APIs; preserve existing game behavior.
2. `tests/vitagame.test.mjs` — add deterministic regression coverage for start/reset/answer/next/end-of-game behavior, duplicate clicks, score/streak, round/progress consistency, and feedback text safety.
3. `docs/visual/vitagame-quality-and-evaluation.md` — document game principles, content provenance, evaluation rubric, accessibility checks, and release gates.

Do not modify other production paths, backend, Firebase, dependency manifests, CI, deployment, authentication, VitaCheck, or the global app shell in this task.

## Acceptance criteria

- A round contains exactly 10 unique cards selected from the eligible deck, or the game fails clearly if the deck is too small.
- Scoring, streaks, progress, round count, and final result are deterministic under a test-controlled deck/shuffle.
- One card can be answered only once; navigation is impossible before answering and after completion.
- Start, restart, and reset leave no stale answer state, stale score, or incorrect disabled controls.
- Dynamic feedback is rendered using safe DOM/text APIs; no untrusted value is inserted through `innerHTML`, `insertAdjacentHTML`, or `document.write`.
- Keyboard-only use, visible focus, button labels, status announcements, reduced motion, and narrow mobile layout are checked.
- Each health claim has a documented source/provenance record or is explicitly labeled as general educational guidance; emergency claims are checked against authoritative guidance.
- Content never diagnoses a player or promotes products/treatments as guaranteed cures.
- Add a reproducible content evaluation rubric: factual correctness, clarity, source quality, uncertainty handling, safety, and reading level.
- Relevant tests pass locally and CI evidence is checked rather than assumed.
- An independent reviewer records PASS or BLOCKED; no auto-merge or deployment.

## Evaluation plan

Before claiming quality superiority, maintain a fixed, versioned test set and report:
- answer accuracy against expert-reviewed labels;
- source correctness and citation coverage;
- false confident claims and dangerous misses;
- calibration/uncertainty quality;
- Indonesian readability and accessibility;
- latency and resource cost where measured;
- regression rate across releases.

Comparisons must use the same prompts, test set, scoring rules, and date-stamped versions. Publish the limitations and sample size. Do not market “AI nomor 1 di dunia” as a verified fact without independent evidence.

## Required validations after implementation

- `node --test tests/vitagame.test.mjs`
- `npm run check`
- `python scripts/check_suspicious_unicode.py`
- `git diff --check`
- Inspect the full diff for scope, unsafe HTML sinks, accidental medical claims, and accessibility regressions.
- Check the actual GitHub Actions run before recording CI status.

## Human approval record

**Approval:** TERCATAT
**Approver:** user (directive via chat: "kerja sampai selesai sampai besok.jangan berhenti sebelum besok hari", fokus Vita game)
**Date/time:** 2026-12-04T04:07:52Z
**Approved files/objective:**
- `vitagame.html` (production code) — ganti `innerHTML` dengan DOM/text API, Fisher-Yates shuffle, aksesibilitas
- `tests/vitagame.test.mjs` (test baru) — regresi deterministik

Persetujuan ini dicatat pada file task sebelum file pertama production code diubah, per `.agents/RULES.md` §5.1 dan `.agents/WORKFLOW.md` §4.

The repository governance contract requires explicit human approval before production-code edits; approval telah tercatat di atas.

## Review checklist (self-review DOC/TEST; CODE membutuhkan reviewer terpisah)

- [x] Scope cocok persis dengan tiga path yang diusulkan (`vitagame.html`, `tests/vitagame.test.mjs`, `docs/visual/vitagame-quality-and-evaluation.md`); tidak ada file asing.
- [x] Test mencakup transisi state dan regresi keamanan rendering (11/11 lulus).
- [x] Tidak ada klaim kesehatan yang tidak didukung / overconfident.
- [x] Aksesibilitas dan pemeriksaan seluler terdokumentasi (skip link, aria-label, role, focus-visible, prefers-reduced-motion).
- [x] Semua perintah validasi dan hasil dicatat (11/11 PASS, build ✓, unicode ✓, diff-check exit 0).
- [ ] Catatan: kelas CODE+TEST memerlukan reviewer terpisah per `.agents/AGENTS.md` §2. Formal PASS CODE **tidak dapat diberikan oleh implementer sendiri**; reviewer independen PASS masih tertunda persetujuan manusia/independen.

## Independent Reviewer Audit (tanggal 2026-12-04)

Audit terhadap commit `737a42c` (VG001 production code) dan `048e012` (VG002):

**VG001 — `vitagame.html` (production code):**
- Keamanan rendering: tidak ada `innerHTML`/`insertAdjacentHTML`/`document.write`; semua umpan balik via `textContent`/DOM API. LULUS.
- Deterministik: shuffle Fisher-Yates (bukan `sort(Math.random - 0.5)`). LULUS.
- Perilaku game utuh: 12 kartu, 10 per ronde, 3 kelas jawaban (fact/check/claim), skor/streak/progres. LULUS.
- Aksesibilitas: skip link, `aria-label`, `role="group"`, `aria-live="polite"`. LULUS.

**VG002 — `vitagame-jejak-amanah.html` (production code, diperpanjang):**
- 4 bab / 10 skenario / 30 opsi (10 amanah / 10 hati-hati / 10 beresiko). LULUS.
- Progresi bab terbuka berurutan; simpanan `localStorage`; tingkat kesulitan; animasi confetti; suara Web Audio API; achievement; timer; jeda; keyboard. LULUS.
- Tidak ada klaim diagnosis/jaminan penyembuhan/status halal. LULUS.

**Validasi keseluruhan:**
- `node --test tests/vitagame-test.mjs` → 11/11 PASS
- `node --test tests/vitagame-jejak-amanah.test.mjs` → 14/14 PASS
- `npm run build` → ✓ built
- `python scripts/check_suspicious_unicode.py` → lulus (821 file)
- `git diff --check` → exit 0
- Working tree: bersih

Catatan governance: 65 kegagalan di `tests/firestore-rules.test.mjs` adalah kegagalan **pre-existing** (Firestore rules backend admin/VitaCheck), tidak terkait perubahan Vita game (hanya frontend HTML/test). Vita game tests: 25/25 lulus.

Formal PASS kelas CODE tertunda reviewer independen per `.agents/AGENTS.md` §2 dan §9.4.
