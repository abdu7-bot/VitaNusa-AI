#!/usr/bin/env python3
"""Validate ancient-tech evidence entries against the classification framework.

Usage: python scripts/validate_ancient_tech.py research/ancient-tech/entries.json

No third-party dependencies. Exit 0 = all valid, 1 = errors found.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

FUNCTIONS = {"automation", "astronomy", "medical", "military", "other"}
TIERS = ["physical", "textual", "secondary", "claim_only"]
CONFIDENCE = {"high", "medium", "low"}
FACT_VS = {"fact", "hypothesis", "unverified_narrative"}
REQUIRED = [
    "id", "name", "civilization", "function", "claim",
    "evidence", "evidenceTier", "confidence", "factVsSpeculation",
]


def highest_tier(evidence: dict) -> str:
    for tier in ("physical", "textual", "secondary"):
        if evidence.get(tier):
            return tier
    return "claim_only"


def validate_entry(entry: dict, index: int) -> list[str]:
    errors: list[str] = []
    where = f"entry[{index}]"
    if not isinstance(entry, dict):
        return [f"{where}: not an object"]

    for field in REQUIRED:
        if field not in entry:
            errors.append(f"{where}: missing field '{field}'")
    if errors:
        return errors

    if entry["function"] not in FUNCTIONS:
        errors.append(f"{where}: invalid function '{entry['function']}'")
    if entry["confidence"] not in CONFIDENCE:
        errors.append(f"{where}: invalid confidence '{entry['confidence']}'")
    if entry["factVsSpeculation"] not in FACT_VS:
        errors.append(f"{where}: invalid factVsSpeculation '{entry['factVsSpeculation']}'")

    evidence = entry.get("evidence")
    if not isinstance(evidence, dict):
        errors.append(f"{where}: 'evidence' must be an object")
        return errors
    for key in ("physical", "textual", "secondary"):
        if not isinstance(evidence.get(key), list):
            errors.append(f"{where}: evidence.{key} must be a list")

    expected = highest_tier(evidence)
    if entry["evidenceTier"] != expected:
        errors.append(
            f"{where}: evidenceTier '{entry['evidenceTier']}' != highest present '{expected}'"
        )
    if expected == "claim_only":
        if entry["confidence"] != "low":
            errors.append(f"{where}: claim_only must have confidence 'low'")
        if entry["factVsSpeculation"] == "fact":
            errors.append(f"{where}: claim_only cannot be 'fact'")
    if "openQuestions" in entry and not isinstance(entry["openQuestions"], list):
        errors.append(f"{where}: 'openQuestions' must be a list")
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
    seen_ids: set[str] = set()
    for i, entry in enumerate(entries):
        all_errors.extend(validate_entry(entry, i))
        if isinstance(entry, dict) and entry.get("id") in seen_ids:
            all_errors.append(f"entry[{i}]: duplicate id '{entry.get('id')}'")
        elif isinstance(entry, dict):
            seen_ids.add(entry.get("id"))

    if all_errors:
        print(f"FAIL: {len(all_errors)} error(s)")
        for e in all_errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: {len(entries)} entry/entries valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))