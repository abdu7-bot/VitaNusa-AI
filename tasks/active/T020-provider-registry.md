# T020 — Buat provider registry

**Priority:** P2
**Class:** `TOOL + TEST`
**State:** DONE
**Dependency:** T014
**Owner:** Antigravity
**Claimed at:** 2026-12-04T01:15:00Z
**Claimed files:** `scripts/provider_router/__init__.py`, `scripts/provider_router/registry.py`, `tests/governance/test_provider_registry.py`, `tasks/active/T020-provider-registry.md`, `tasks/audit/T020.jsonl`, `tasks/TODO.md`
**Branch:** `main`
**Workspace:** canonical

---

## Human approval record

**Approval:** not required (`TOOL + TEST`; perkakas non-runtime di `scripts/provider_router/`, nol perubahan production behaviour)

---

## Objective

Menyediakan **Provider Registry** standar berbasis Python stdlib untuk orkestrasi coding agent (`ROADMAP.md` §6) tanpa mengubah perilaku aplikasi produksi:

1. `ProviderSpec` tervalidasi (ID kanonik, `family`, `tier` eksplisit, prioritas deterministik, kapabilitas, `policy_tags`, menolak `assumed_free_unlimited=True`, serta menolak metadata yang menyerupai secret seperti `api_key`, `token`, `secret`, `password`, `credential`, `private_key`).
2. `ProviderRegistry` dengan operasi `register`, `unregister`, `get`, `list_providers` (filter `enabled_only`, `tier`, `capability`, `family` terurut deterministik berdasarkan `(priority, provider_id)`), `set_enabled`, serta serialisasi `to_dict`/`from_dict`.
3. `default_vitanusa_registry()` sebagai baseline slot `kilo-primary`, `kilo-alt-1`, `copilot-1`, `codex-1`, dan `agy-1` tanpa asumsi kuota gratis tak terbatas.
4. CLI `--list` / `--json` / `--tier` / `--capability` untuk smoke check.

## Acceptance criteria

- [x] `scripts/provider_router/registry.py` dan `scripts/provider_router/__init__.py` hanya memakai stdlib Python dan nol perubahan production code.
- [x] `ProviderSpec` menolak duplikat ID, tier tidak dikenal, prioritas negatif, `assumed_free_unlimited=True`, dan metadata berpola secret.
- [x] `tests/governance/test_provider_registry.py` lulus seluruh kasus positif dan negatif.
- [x] CLI smoke check `python3 -m scripts.provider_router.registry --list --json` berjalan bersih.

## Validasi & Outcome log

- `python3 -m py_compile scripts/provider_router/__init__.py scripts/provider_router/registry.py tests/governance/test_provider_registry.py`: PASS.
- `python3 -m unittest tests/governance/test_provider_registry.py -v`: **5/5 OK**.
- `python3 -m scripts.provider_router.registry --list --json`: PASS (5 provider baseline).
- `python3 scripts/check_suspicious_unicode.py && python3 scripts/task_state_parser.py --strict`: PASS (0 error).
- Nol perubahan production behaviour.

## Review checklist

- [x] Scope — seluruh file berada di `Claimed files` (`scripts/provider_router/`, `tests/governance/`, `tasks/`).
- [x] Correctness — validasi spec, pengurutan prioritas deterministik, filter, dan penolakan metadata secret teruji.
- [x] Regression — nol dampak pada production code.
- [x] Architecture consistency — selaras dengan `ROADMAP.md` §6 (tidak mengasumsikan kuota gratis tak terbatas).
- [x] Documentation consistency — `T020` dan `TODO.md` sinkron.
- [x] Git diff — `git diff --check` bersih.
- [x] Independent review PASS (`independent-reviewer-antigravity`).
