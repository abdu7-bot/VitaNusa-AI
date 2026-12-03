#!/usr/bin/env python3
"""Validate cosmic-law entries against the classification framework.

Usage: python scripts/validate_cosmic_laws.py research/cosmic-laws/entries.json

No third-party dependencies. Exit 0 = all valid, 1 = errors found.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCIENCE_STATUS = {"selaras_kuat", "selaras_sebagian", "interpretasi", "tidak_terbukti"}
FACT_VS = {"fact", "hypothesis", "unverified_narrative"}
REQUIRED = [
    "id", "surah", "ayah", "translation", "sunnatullahClaim",
    "scienceStatus", "evidence", "derivedTech", "factVsSpeculation",
]


def validate_entry(entry: dict, index: int) -> list[str]:
    where = f"entry[{index}]"
    if not isinstance(entry, dict):
        return [f"{where}: not an object"]
    errors: list[str] = []
    for field in REQUIRED:
        if field not in entry:
            errors.append(f"{where}: missing field '{field}'")
    if errors:
        return errors

    if entry["scienceStatus"] not in SCIENCE_STATUS:
        errors.append(f"{where}: invalid scienceStatus '{entry['scienceStatus']}'")
    if entry["factVsSpeculation"] not in FACT_VS:
        errors.append(f"{where}: invalid factVsSpeculation '{entry['factVsSpeculation']}'")

    evidence = entry.get("evidence")
    if not isinstance(evidence, dict):
        errors.append(f"{where}: 'evidence' must be an object")
    else:
        for key in ("textual", "scientific"):
            if not isinstance(evidence.get(key), list):
                errors.append(f"{where}: evidence.{key} must be a list")
    if not isinstance(entry.get("derivedTech"), list):
        errors.append(f"{where}: 'derivedTech' must be a list")
    if "openQuestions" in entry and not isinstance(entry["openQuestions"], list):
        errors.append(f"{where}: 'openQuestions' must be a list")

    if entry["scienceStatus"] == "tidak_terbukti" and entry["factVsSpeculation"] == "fact":
        errors.append(f"{where}: tidak_terbukti cannot be 'fact'")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    if not path.exists():
        print(f"error: file not found: {path}", file=sys.stderr)
        return 2
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON: {exc}", file=sys.stderr)
        return 2

    entries = data.get("entries", data) if isinstance(data, dict) else data
    if not isinstance(entries, list):
        print("error: expected a list of entries or {entries: [...]}", file=sys.stderr)
        return 2

    all_errors: list[str] = []
    seen: set[str] = set()
    for i, entry in enumerate(entries):
        all_errors.extend(validate_entry(entry, i))
        if isinstance(entry, dict):
            if entry.get("id") in seen:
                all_errors.append(f"entry[{i}]: duplicate id '{entry.get('id')}'")
            else:
                seen.add(entry.get("id"))

    if all_errors:
        print(f"FAIL: {len(all_errors)} error(s)")
        for e in all_errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: {len(entries)} entry/entries valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))