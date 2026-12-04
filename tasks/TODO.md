# VitaNusa-AI — TODO

Dokumen ini adalah antrean pekerjaan aktif yang menjadi sumber utama autonomous coding.

## Cara kerja

Agent wajib mengambil **satu task** pada satu waktu, mengikuti `.agents/WORKFLOW.md`, lalu memindahkan task melalui:

`READY → ACTIVE → TESTING → REVIEW → DONE`

Jika terblokir: `ACTIVE → BLOCKED`.

## P0 — Governance & Safety

- [x] T001 Audit repository dan catat baseline struktur, test, dependency, dan runtime. (DONE; `docs/architecture/BASELINE.md`)
- [x] T002 Validasi `.agents/AGENTS.md`, `.agents/RULES.md`, `.agents/WORKFLOW.md`, dan `.agents/ARCHITECTURE.md` terhadap kondisi repository. (DONE; kontrak governance di `.agents/*` dengan kelas task per kategori dan anchor guard `scripts/check_agent_governance.py`, rincian dan remediasi R1-R5 di `tasks/active/T002-agent-governance.md`)
- [x] T003 Tetapkan mekanisme task locking agar dua agent tidak mengerjakan file/task yang sama. (DONE; kontrak fondasi multi-agent di `docs/orchestration/`: isolation, registry, locking, assignment, review, validation contract, dan audit trail contract; automasi lock dan bootstrap worker dicatat sebagai follow-up di `tasks/active/T003-multi-agent-orchestration.md`; revisi T003-R1 merekonsiliasi model workspace, kewenangan Integrator, urutan pipeline, dan audit reference)
- [x] T004 Buat checkpoint/rollback workflow yang aman untuk autonomous coding. (DONE; remediasi lokal TECH-1..TECH-4 + Round 6 + Round 7 lulus `119` test di `tests/governance/test_task_checkpoint.py`, lolos independent review `de082561` PASS, dan di-commit di `main`; detail di `tasks/active/T004-checkpoint-and-rollback.md`)
- [x] T005 Tambahkan audit log untuk setiap autonomous task. (DONE; persistence JSONL berantai hash `scripts/task_audit_log.py` + gerbang CI `scripts/check_task_enforcement.py` + job `governance-enforcement` di `.github/workflows/ci.yml`, lolos independent review `43da4009` PASS, dan di-commit di `main`; detail di `tasks/active/T005-autonomous-task-audit-log-and-ci-enforcement.md`)
- [x] T006 Perketat penegakan governance & CI (path terawasi penuh, gate approval manusia, cek Claimed files, integrasi task_state_parser, pelaporan review jujur). (DONE; implementasi + validasi `15/15` enforcement dan `154/154` governance test lulus, independent review `independent-reviewer-dcae837b` PASS, audit log `tasks/audit/T006.jsonl` terverifikasi; detail di `tasks/active/T006-governance-enforcement-hardening.md`)
- [x] T007 Remediasi backend VN-BACKEND-003: offload async `/ask` (P1-B) + fsync audit log (P2-C). (DONE; `backend/app/main.py`, `backend/app/audit_log.py`; independent review `independent-reviewer-dca4bc42` PASS, audit log `tasks/audit/T007.jsonl` terverifikasi; detail di `tasks/active/T007-backend-async-audit-durability.md`)
- [x] T008 Hardening keamanan backend VN-BACKEND-003: deteksi kegagalan tulis (P3-F), HSTS produksi (P3-D), perketat CORS produksi (P2-D). (DONE; `backend/app/{feedback,audit_log,security_middleware,main}.py`; independent review `independent-reviewer-dca39650` PASS, audit log `tasks/audit/T008.jsonl` terverifikasi; detail di `tasks/active/T008-backend-security-hardening.md`)
- [x] VN-RECOVERY-003 Perbaiki blocker boot frontend (duplikat `joinJamaah`, `logProgress` async, listener ganda) + hardening P1 (check-in reaksi, batasan ibadah, CI anti-patterns). (DONE; diselesaikan Kilo atas perintah owner; `assets/js/modules/jamaah.js`, `assets/js/main.js`, `firestore.rules`, `backend/app/policies/multiplayer_safety.py`; audit 4 entri; detail di `tasks/active/VN-RECOVERY-003-frontend-boot-fix.md`)
- [x] T015 Blocker: VN-RECOVERY-003 memakai ID non-kanonik → 3 gate governance global merah. Wajib ganti ke ID kanonik (contoh diff + tenggat 2026-12-03T09:00:00Z di file). (DONE; diselesaikan via T016 intake toleran + T028 anchor kanonik; gate hijau; detail di `tasks/active/T015-vn-recovery-003-canonical-id-blocker.md`)
- [x] T016 Intake ID toleran (longgar di intake, normalisasi + warning di dalam) agar satu string non-kanonik tak menghentikan rantai gate. (DONE; `scripts/task_state_parser.py`, `scripts/task_audit_log.py`, 4/4 test, independent review `independent-reviewer-dc9e38b4` PASS; gate global hijau, VN-RECOVERY-003 = warning; detail di `tasks/active/T016-tolerant-task-id-intake.md`)
- [x] T017 Eskalasi ke log terpisah hash-chained (`escalations.jsonl`) + similarity failure matching. (DONE; `scripts/check_task_enforcement.py`, 5/5 test, T014 5/5 tetap lulus, gate hijau; detail di `tasks/active/T017-escalation-log-and-similarity.md`)
- [x] T018 Identity-debt ledger hash-chained (`identity-debt.jsonl`) + gate sekunder `--block-on-identity-debt` (merah hanya bila overdue; gate utama tetap hijau). Generik, prosedural (owner token / dual-signoff). (DONE; `scripts/identity_debt.py`, 8/8 test, 38/38 regresi, gate hijau; detail di `tasks/active/T018-identity-debt-ledger.md`)
- [x] T019 Wire `--open-identity-debt` + `--block-on-identity-debt` ke CI. (DONE; `.github/workflows/ci.yml`, gate lokal hijau, anti-patterns 14/14; detail di `tasks/active/T019-wire-identity-debt-ci.md`)
- [x] T027 Close gate hardening: self-close ditolak (worker tak bisa menutup utangnya sendiri) + `opened_by` + `self_closed`. (DONE; `scripts/identity_debt.py`, 12/12 test, 42/42 regresi, gate hijau; detail di `tasks/active/T027-close-gate-hardening.md`)
- [x] T029 Gamifikasi & wellbeing: 8 modul JS + policy (user_wellbeing, islamic_boundary, registry) + 4 docs. (DONE; syntax OK, anti-patterns 14/14, review PASS; detail di `tasks/active/T029-gamification-wellbeing.md`)
- [x] T036 Review fixes: multiplayer_safety BLOCKING (classify_risk→evaluate_safety), serverTimestamp, querySelectorAll, ayah property, getApps pattern, rules progress guard. (DONE; py_compile/node OK, anti-patterns 14/14; detail di `tasks/active/T036-review-fixes.md`)
- [x] T037 Unit test multiplayer_safety (9/9: emergency, high-risk, ibadah, commercial, privacy, coercion, comparison, streak-anxiety, normal). (DONE; cegah regresi safety; detail di `tasks/active/T037-multiplayer-safety-tests.md`)
- [x] T038 Firestore rules hardening: diff().affectedKeys() (8 validator), mentorship userIds, jamaahs creator-only, mentorship_requests rule, insights signedIn. (DONE; brace balanced; **emulator test belum dijalankan** — wajib sebelum deploy; detail di `tasks/active/T038-firestore-rules-hardening.md`)
- [x] T039 Follow-up: vitapath halaqahId (dataset, bukan literal), checkInUpdate reactions diff (izinkan reaktor kedua). (DONE; node/rules/anti-patterns OK; D-10 mentorship create path tetap terdokumentasi; detail di `tasks/active/T039-followup-fixes.md`)
- [x] T047 Post-push fixes: multiplayer_safety guard (hanya konteks sosial; medical_safety dominan), member join chicken-egg (creator), pact/jamaah payload (serverTimestamp + field), jamaah getApp. (DONE; multiplayer 10/10, anti 14/14; #3 reaksi & #4 vitapath dataset terdokumentasi; detail di `tasks/active/T047-post-push-fixes.md`)
- [x] T048 Post-review fixes: pact timestamp saat send (marker __serverTimestamps), named Firebase app (vitanusa-public) di jamaah/pact/halaqah/multiplayer-sync, pact history Timestamp.toDate(), reactions merge, vitapath halaqahId dari container + payload share valid, isValidPact+createdAt, T047 audit terikat git. (DONE; node/rules/anti 14/14/multiplayer 10/10; detail di `tasks/active/T048-post-review-fixes.md`)
- [x] T049 Review T048 NO-GO fixes: reaksi Halaqah dibaca dari dokumen check-in subkoleksi (bukan currentHalaqah.checkIns) + merge peta lengkap, T047 audit mencatat aed48f5 + pemetaan T040→T047. (DONE; node/rules/anti 14/14/multiplayer 10/10; detail di `tasks/active/T049-review-t048-fixes.md`)
- [x] T059 Review T049 NO-GO fixes: model check-in bersarang {date}/{uid} + subscription subkoleksi, reaksi atomik field-path + rekonsiliasi gagal sync (onMutationFailed), implementation_commit_sha terstruktur + diverifikasi verifier. (DONE; node/rules/anti 14/14/multiplayer 10/10/audit 17/17; detail di `tasks/active/T059-review-t049-fixes.md`)
- [x] T067 Tadabbur Malam reminder: kartu refleksi ayat otomatis 18:00–06:00, hilang pagi, konten berganti tiap malam, dismiss per malam; wiring main.js. (DONE; node/anti OK; detail di `tasks/active/T067-tadabbur-malam.md`)
- [x] T068 Tadabbur Malam permanen versi sehat: anti dobel-render, hormati prefers-reduced-motion, napas 4-7-8 terpandu opsional (etis, tanpa dark pattern). (DONE; node/anti OK; detail di `tasks/active/T068-tadabbur-permanen.md`)
- [x] T069 Transparency log ber-signature: entri hash-chain + HMAC (kapan, ke mana), panel verifikasi tamper-evident, wiring main.js. (DONE; node/anti OK; detail di `tasks/active/T069-transparency-log.md`)
- [x] T076 Dokumen hardening hardware & OS privasi: checklist jujur (fakta vs spekulasi) — kill switch fisik, Coreboot, Tails/Qubes, blacklist, null sink, deteksi metadata. (DONE; detail di `docs/vitanusa-hardware-privacy-hardening.md`)
- [x] T077 Alat klasifikasi bukti teknologi kuno: framework tier bukti + JSON schema + validator stdlib + contoh (fakta vs narasi). (DONE; validator PASS/FAIL OK; detail di `research/ancient-tech/`)
- [x] T078 Perkaya entri Antikythera: bukti tekstual/sekunder (Nature 2006/2008, UCL 2021, replika) + openQuestions jujur; schema/validator dukung openQuestions. (DONE; validator PASS 4; detail di `research/ancient-tech/sample-entries.json`)
- [x] T079 Kategori hukum kosmik (sunnatullah): 7 ayat + scienceStatus + derivedTech + validator; ayat=fakta, keselarasan=interpretasi, narasi penindasan=unverified. (DONE; validator PASS 7; detail di `research/cosmic-laws/`)
- [x] T080 Integrasi hukum alam/pola ke aplikasi: modul cosmic-laws (panel "🌌 Hukum Alam", 7 pola) + wiring main.js; fiqih/fatwa tidak diintegrasikan. (DONE; node/anti OK; detail di `assets/js/modules/cosmic-laws.js`)
- [x] T081 Perbaiki blocker lokal: crash/XSS/listener `products/index.html`, akurasi ayat `products/products.json`, copy aset di `vite.config.js`, regenerasi `package-lock.json`, rekonsiliasi header `T059`, dan bersihkan `.tmp/`. (DONE; detail di `tasks/active/T081-local-blockers-products-and-governance.md`)
- [x] T082 Upgrade otak backend `/ask`: perluas deteksi intent alami & safety override `health_general` (`intent_router.py`), perluas knowledge base terverifikasi (`knowledge_base.py`), dan unit test regresi. (DONE; detail di `tasks/active/T082-backend-brain-intent-and-knowledge-upgrade.md`)
- [x] VN-SEC-004 Security & structural debt register (D-01..D-10: rate-limit, atribusi sesi, sole-writer, drift-detector, jalur keluar data, dual-control, chicken-egg, XSS, timestamp/payload, mentorship/action_type). (DONE; DOC register; implementasi tiap D-xx butuh task CODE/TEST/ADR + approval + multi-party; detail di `tasks/active/VN-SEC-004-security-debt.md`)

## VitaGame quality track

- [x] VG001 Tingkatkan kualitas, keamanan rendering, aksesibilitas, dan evaluasi VitaGame; implementasi production telah disetujui dan selesai (`tasks/active/VG001-vitagame-quality-and-evaluation.md`): `vitagame.html` innerHTML→DOM API + Fisher-Yates, `tests/vitagame.test.mjs` (11 tes), `docs/visual/vitagame-quality-and-evaluation.md`; validasi 11/11, build, unicode, diff-check lulus.


## P1 — Task Orchestrator

- [x] T010 Implementasikan task-state parser untuk `TODO.md`, `active/`, dan `BACKLOG.md`. (DONE; `scripts/task_state_parser.py` + `tests/governance/test_task_state_parser.py` lulus `8/8` dan `143/143` `tests/governance/`, `--strict` `0` error, lolos independent review `ffe5685a` PASS; detail di `tasks/active/T010-task-state-parser.md`)
- [x] T011 Implementasikan task dependency checking. (DONE; `scripts/task_state_parser.py` `check_task_dependencies` + `--check-deps`, 8/8 test, independent review `independent-reviewer-dca1f010` PASS, audit log `tasks/audit/T011.jsonl` terverifikasi; detail di `tasks/active/T011-task-dependency-checking.md`)
- [x] T012 Implementasikan test gate sebelum task dinyatakan DONE. (DONE; `scripts/check_task_enforcement.py` `--require-test-evidence` 16/16 test, independent review `independent-reviewer-dca11150` PASS, audit log `tasks/audit/T012.jsonl` terverifikasi; detail di `tasks/active/T012-test-gate-before-done.md`)
- [x] T013 Implementasikan failure/blocked handling. (DONE; `scripts/task_state_parser.py` `check_blocked_handling` + `--check-blocked`, 12/12 test, independent review `independent-reviewer-dca06d92` PASS, audit log `tasks/audit/T013.jsonl` terverifikasi; detail di `tasks/active/T013-failure-blocked-handling.md`)
- [x] T014 Implementasikan stop condition untuk kegagalan berulang. (DONE; `scripts/check_task_enforcement.py` `check_repeated_failures` (eskalasi log, bukan hard-stop) + `--check-failures`, 5/5 test, independent review `independent-reviewer-dc9f67cf` PASS, audit log `tasks/audit/T014.jsonl` terverifikasi; detail di `tasks/active/T014-stop-condition-repeated-failures.md`)

## P2 — Provider Router

- [x] T020 Buat provider registry. (DONE; `scripts/provider_router/registry.py` + `tests/governance/test_provider_registry.py`, detail di `tasks/active/T020-provider-registry.md`)
- [x] T021 Buat health check provider. (DONE; `scripts/provider_router/health.py` + `tests/governance/test_provider_health.py`, detail di `tasks/active/T021-provider-health-check.md`)
- [x] T022 Buat quota tracking. (DONE; `scripts/provider_router/quota.py` + `tests/governance/test_provider_quota.py`, detail di `tasks/active/T022-provider-quota-tracking.md`)
- [x] T023 Buat fallback/retry dengan backoff. (DONE; `scripts/provider_router/retry.py` + `tests/governance/test_provider_retry.py`, detail di `tasks/active/T023-provider-fallback-retry.md`)
- [x] T024 Buat circuit breaker. (DONE; `scripts/provider_router/circuit_breaker.py` + `tests/governance/test_provider_circuit_breaker.py`, detail di `tasks/active/T024-provider-circuit-breaker.md`)
- [x] T025 Integrasikan Kilo sebagai provider utama/fallback. (DONE; `scripts/provider_router/kilo.py` + `tests/governance/test_provider_kilo.py`, detail di `tasks/active/T025-kilo-provider-integration.md`)
- [x] T026 Siapkan adapter Copilot, Codex, dan Agy tanpa menganggap quota gratis selalu tersedia. (DONE; `scripts/provider_router/adapters.py` + `tests/governance/test_provider_adapters.py`, detail di `tasks/active/T026-copilot-codex-agy-adapters.md`)

## P3 — Knowledge Foundation

- [x] T030 Audit pipeline ingestion yang sudah ada. (DONE; `docs/architecture/knowledge-ingestion-audit.md`, detail di `tasks/active/T030-audit-ingestion-pipeline.md`)
- [x] T031 Tetapkan schema metadata sumber. (DONE; `backend/app/knowledge/schema.py` + `backend/tests/test_knowledge_schema.py`, detail di `tasks/active/T031-source-metadata-schema.md`)
- [x] T032 Implementasikan provenance per chunk. (DONE; `backend/app/knowledge/provenance.py` + `backend/tests/test_knowledge_provenance.py`, detail di `tasks/active/T032-chunk-provenance.md`)
- [x] T033 Implementasikan deduplication. (DONE; `backend/app/knowledge/dedup.py` + `backend/tests/test_knowledge_dedup.py`, detail di `tasks/active/T033-knowledge-deduplication.md`)
- [x] T034 Implementasikan structured chunking. (DONE; `backend/app/knowledge/chunker.py` + `backend/tests/test_knowledge_chunker.py`, detail di `tasks/active/T034-structured-chunking.md`)
- [x] T035 Implementasikan hybrid retrieval. (DONE; `backend/app/knowledge/retrieval.py` + `backend/app/knowledge_base.py` + `backend/tests/test_knowledge_retrieval.py`, detail di `tasks/active/T035-hybrid-retrieval.md`)

## P4 — Islamic Knowledge Layer

- [x] T040 Audit sumber Al-Qur'an yang digunakan. (DONE; `docs/architecture/quran-sources-audit.md`, detail di `tasks/active/T040-audit-quran-sources.md`)
- [x] T041 Implementasikan validasi teks Arab Al-Qur'an. (DONE; `backend/app/islamic/quran_validator.py` + `backend/tests/test_quran_validator.py`, detail di `tasks/active/T041-quran-arabic-validation.md`)
- [x] T042 Pisahkan teks Arab dan terjemahan. (DONE; `backend/app/islamic/text_separation.py` + `backend/tests/test_islamic_text_separation.py`, detail di `tasks/active/T042-separate-arabic-and-translation.md`)
- [x] T043 Audit metadata hadits: kitab, nomor, matan, sanad bila tersedia, dan status kualitas. (DONE; `docs/architecture/hadith-metadata-audit.md` + `backend/tests/test_hadith_metadata_audit.py`, detail di `tasks/active/T043-audit-hadith-metadata.md`)
- [x] T044 Implementasikan metadata tafsir dan sumber ulama. (DONE; `backend/app/islamic/tafsir_metadata.py` + `backend/tests/test_tafsir_metadata.py`, detail di `tasks/active/T044-tafsir-scholar-metadata.md`)
- [x] T045 Implementasikan pemisahan ijma', ikhtilaf, dan pendapat ulama. (DONE; `backend/app/islamic/scholarly_taxonomy.py` + `backend/tests/test_scholarly_taxonomy.py`, detail di `tasks/active/T045-scholarly-epistemic-taxonomy.md`)
- [x] T046 Implementasikan conflict detection antar sumber. (DONE; `backend/app/islamic/conflict_detector.py` + `backend/tests/test_islamic_conflict_detector.py`, detail di `tasks/active/T046-islamic-conflict-detection.md`)

## P5 — Arabic Verification

- [x] T050 Unicode/script normalization. (DONE; `backend/app/arabic/normalizer.py` + `backend/tests/test_arabic_normalizer.py`, detail di `tasks/active/T050-arabic-unicode-normalization.md`)
- [x] T051 Exact Arabic text verification. (DONE; `backend/app/arabic/exact_verifier.py` + `backend/tests/test_arabic_exact_verifier.py`, detail di `tasks/active/T051-exact-arabic-verification.md`)
- [x] T052 Tokenization. (DONE; `backend/app/arabic/tokenizer.py` + `backend/tests/test_arabic_tokenizer.py`, detail di `tasks/active/T052-arabic-tokenization.md`)
- [x] T053 Lemma/root analysis. (DONE; `backend/app/arabic/lemma_root.py` + `backend/tests/test_arabic_lemma_root.py`, detail di `tasks/active/T053-arabic-lemma-root.md`)
- [x] T054 Morphology/sharf verification. (DONE; `backend/app/arabic/morphology.py` + `backend/tests/test_arabic_morphology.py`, detail di `tasks/active/T054-arabic-morphology-sharf.md`)
- [x] T055 Syntax/nahwu verification. (DONE; `backend/app/arabic/syntax.py` + `backend/tests/test_arabic_syntax.py`, detail di `tasks/active/T055-arabic-syntax-nahwu.md`)
- [x] T056 Arabic dictionary lookup. (DONE; `backend/app/arabic/dictionary.py` + `backend/tests/test_arabic_dictionary.py`, detail di `tasks/active/T056-arabic-dictionary-lookup.md`)
- [x] T057 Contextual semantic verification. (DONE; `backend/app/arabic/semantics.py` + `backend/tests/test_arabic_semantics.py`, detail di `tasks/active/T057-arabic-contextual-semantics.md`)
- [x] T058 Confidence + provenance result. (DONE; `backend/app/arabic/pipeline.py` + `backend/tests/test_arabic_pipeline.py`, detail di `tasks/active/T058-arabic-confidence-provenance.md`)

## P6 — Answer Verification

- [x] T060 Intent classification. (DONE; `backend/app/verification/intent_classifier.py` + `backend/tests/test_verification_intent.py`, detail di `tasks/active/T060-verification-intent-classification.md`)
- [x] T061 Evidence retrieval. (DONE; `backend/app/verification/evidence_retriever.py` + `backend/tests/test_verification_retrieval.py`, detail di `tasks/active/T061-verification-evidence-retrieval.md`)
- [x] T062 Claim-to-source mapping. (DONE; `backend/app/verification/claim_mapper.py` + `backend/tests/test_verification_claim_mapper.py`, detail di `tasks/active/T062-verification-claim-mapper.md`)
- [x] T063 Citation-first answer generation. (DONE; `backend/app/verification/citation_generator.py` + `backend/tests/test_verification_citation_generator.py`, detail di `tasks/active/T063-verification-citation-generator.md`)
- [x] T064 Distinguish dalil, scholarly opinion, analysis, and inference. (DONE; `backend/app/verification/epistemic_labels.py` + `backend/tests/test_verification_epistemic_labels.py`, detail di `tasks/active/T064-verification-epistemic-labels.md`)
- [x] T065 Uncertainty handling. (DONE; `backend/app/verification/uncertainty.py` + `backend/tests/test_verification_uncertainty.py`, detail di `tasks/active/T065-verification-uncertainty.md`)
- [x] T066 Safety review before answer. (DONE; `backend/app/verification/safety_gate.py` + `backend/tests/test_verification_safety_gate.py`, detail di `tasks/active/T066-verification-safety-gate.md`)

## P7 — Production

- [x] T070 Unit/integration/API/security test coverage audit. (DONE; `docs/architecture/production-test-coverage-audit.md` + `backend/tests/test_production_coverage_audit.py`, detail di `tasks/active/T070-test-coverage-audit.md`)
- [x] T071 Arabic verification regression suite. (DONE; `backend/tests/test_arabic_regression_suite.py`, detail di `tasks/active/T071-arabic-regression-suite.md`)
- [x] T072 Citation/provenance regression suite. (DONE; `backend/tests/test_citation_provenance_regression.py`, detail di `tasks/active/T072-citation-provenance-regression.md`)
- [x] T073 Observability and health dashboard. (DONE; `backend/app/observability.py` + `GET /health/dashboard` + `backend/tests/test_observability_dashboard.py`, detail di `tasks/active/T073-observability-health-dashboard.md`)
- [x] T074 Backup and recovery test. (DONE; `scripts/test_backup_recovery.py` + `tests/governance/test_backup_recovery.py`, detail di `tasks/active/T074-backup-recovery-test.md`)
- [x] T075 End-to-end autonomous smoke test. (DONE; `scripts/e2e_autonomous_smoke.py` + `backend/tests/test_e2e_autonomous_smoke.py`, detail di `tasks/active/T075-e2e-autonomous-smoke.md`)

## P8 — Local-First Modern AI Stack Integration

- [x] T083 Integrasi live P5 Arabic Verification & P6 Answer Safety Gate ke `/ask` serta endpoint `POST /arabic/verify` dan proxy Vite `/arabic`, `/search`. (DONE; `backend/app/schemas.py`, `backend/app/main.py`, `vite.config.js`, `backend/tests/test_live_verification_integration.py`, detail di `tasks/active/T083-live-p5-p6-ask-integration.md`)
- [x] T084 Dense local semantic embeddings via Ollama (`/api/embeddings`) dengan SQLite vector cache pada `HybridKnowledgeIndex`. (DONE; `backend/app/knowledge/embeddings.py`, `backend/app/knowledge/retrieval.py`, `backend/app/knowledge/__init__.py`, `backend/tests/test_knowledge_embeddings.py`, detail di `tasks/active/T084-local-semantic-embeddings.md`)
- [x] T085 Real-time SSE streaming (`/ask/stream`), lencana verifikasi aman, dan Voice AI lokal (`Web Speech API`). (DONE; `backend/app/main.py`, `backend/tests/test_ask_stream.py`, `assets/js/modules/nusa-voice.js`, `assets/js/modules/nusa-chat.js`, `assets/css/nusa-agent.css`, `tests/nusa-voice-and-stream.test.mjs`, detail di `tasks/active/T085-sse-streaming-and-voice-ui.md`)
- [x] T086 Curated health-domain web search (`curatedOnly`) & live Admin observability panel. (DONE; `backend/app/search/curated_domains.py`, `backend/app/schemas.py`, `backend/app/main.py`, `backend/tests/test_curated_web_search.py`, `admin/admin-observability.js`, `admin/index.html`, `tests/admin-observability.test.mjs`, detail di `tasks/active/T086-admin-observability-and-curated-search.md`)
- [x] T087 Perbaikan bug hasil review ulang: sinkronisasi tombol TTS `onEnd`, pembatalan `AbortController`, heartbeat `: keepalive` & disconnect guard `/ask/stream`, circuit breaker embedding per-chunk, serta penyesuaian test shortcut `manifest.webmanifest`. (DONE; `assets/js/modules/nusa-voice.js`, `assets/js/modules/nusa-chat.js`, `backend/app/main.py`, `backend/app/knowledge/retrieval.py`, `tests/pwa-manifest.test.mjs`, detail di `tasks/active/T087-review-bugfixes-and-stream-resilience.md`)
- [x] T088 Audit `origin/main` & maksimalisasi telemetri observabilitas (`/health/dashboard`, metrik `/ask/stream`, runtime LLM model, dan panel Admin AI). (DONE; `backend/app/observability.py`, `admin/admin-observability.js`, `backend/tests/test_observability_dashboard.py`, `tests/admin-observability.test.mjs`, detail di `tasks/active/T088-origin-main-audit-and-maximization.md`)
- [x] T089 Perbaiki kontrak `capabilities` vs `runtime` pada `/health/dashboard` agar `localEmbeddingsConfigured` berada di `runtime` dan seluruh suite E2E backend lulus. (DONE; `backend/app/observability.py`, `backend/tests/test_observability_dashboard.py`, detail di `tasks/active/T089-observability-capabilities-contract-fix.md`)
- [x] T090 Tuntaskan seluruh blocker CI GitHub Actions: selaraskan status `VG001` DONE + `test_task_state_parser.py`, lengkapi `linux-x64` optional deps di `package-lock.json`, serta tambahkan guard `corpus_test_helpers.py` pada 19 test korpus 160MB agar bersih di CI tanpa skip lokal. (DONE; detail di `tasks/active/T090-ci-green-lockfile-vg001-and-corpus-test-guards.md`)
- [x] T091 Selesaikan & gabungkan pekerjaan agen concurrent (`VG002` Jejak Amanah v3 8 bab / 24 skenario, engine v3, GDD `docs/game-design/gut-quest-gdd.md` selaras anti-dark-pattern, serta entrypoint Vite `games`/`vitagame`/`vitagame-jejak-amanah`) ke `origin/main`. (DONE; detail di `tasks/active/T091-complete-vitagame-jejak-amanah-and-gdd-merge.md`)
- [x] T092 Tutup dua identity debt overdue (`debt-20261202-001`, `debt-20261202-002`) via dual-signoff terotorisasi pemilik repo & verifikasi CI governance hijau penuh + instalasi Java 21 lokal untuk `test:firestore-rules`. (DONE; `tasks/audit/identity-debt.jsonl`, detail di `tasks/active/T092-close-overdue-identity-debts.md`)
- [x] T093 Tingkatkan kecerdasan VitaNusa AI end-to-end: resolver tindak lanjut multi-giliran aman, riwayat LLM terstruktur, grounding RAG & `followUpPrompts`, serta UI dalil RTL/rujukan/chip interaktif bebas `innerHTML`. (DONE; detail di `tasks/active/T093-deep-intelligence-contextual-rag-and-rich-chat-ui.md`)
- [x] T094 Hardening menyeluruh keamanan transport SSE (whitelist frame, `sanitize_sse_delta`, `streamId`+`seq`, proteksi replay `Last-Event-ID`, validator klien `validateSseDeltaEvent`) dan perlindungan indirect prompt injection RAG/riwayat LLM/P6 gate. (DONE; detail di `tasks/active/T094-sse-transport-and-indirect-injection-hardening.md`)

## Autonomous completion rule

Agent **tidak boleh** menandai task DONE hanya karena kode berhasil ditulis. Minimal harus ada:

1. perubahan terukur;
2. test/lint/type-check relevan;
3. diff review;
4. tidak melanggar `.agents/RULES.md`;
5. hasil dicatat pada task/audit log.
