"""Tests for T017: similarity failure matching + hash-chained escalation log."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_task_enforcement as enforcement  # noqa: E402


def _write_failures(root: Path, task: str, notes: list[str], action: str = "validate") -> None:
    audit = root / "tasks" / "audit"
    audit.mkdir(parents=True, exist_ok=True)
    path = audit / f"{task}.jsonl"
    base = 1_700_000_000
    lines = []
    for i, note in enumerate(notes):
        entry = {"timestamp": f"2023-11-14T22:{i:02d}:00Z", "action": action, "note": note, "result": "fail"}
        lines.append(json.dumps(entry))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class SimilarityMatchingTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_note_variants_count_as_similar(self) -> None:
        _write_failures(self.root, "T900", ["boom", "Boom!", "boom 1"])
        escalations = enforcement.check_repeated_failures(repo_root=self.root, threshold=3)
        self.assertEqual(len(escalations), 1)
        self.assertIn("T900", escalations[0])

    def test_distinct_notes_do_not_escalate(self) -> None:
        _write_failures(self.root, "T900", ["disk full", "network down", "timeout"])
        escalations = enforcement.check_repeated_failures(repo_root=self.root, threshold=3)
        self.assertEqual(escalations, ())

    def test_normalize_note_strips_digits_and_case(self) -> None:
        self.assertEqual(
            enforcement._normalize_note("Boom 42!!"),
            enforcement._normalize_note("boom"),
        )


class EscalationLogTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_append_is_hash_chained(self) -> None:
        enforcement._append_escalation(self.root, "first")
        enforcement._append_escalation(self.root, "second")
        log = self.root / "tasks" / "audit" / "escalations.jsonl"
        entries = [json.loads(l) for l in log.read_text().splitlines()]
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["prev_sha"], "GENESIS")
        self.assertEqual(entries[1]["prev_sha"], entries[0]["sha"])
        for e in entries:
            self.assertIn("sha", e)
            self.assertEqual(len(e["sha"]), 64)

    def test_sha_matches_payload(self) -> None:
        enforcement._append_escalation(self.root, "payload")
        log = self.root / "tasks" / "audit" / "escalations.jsonl"
        entry = json.loads(log.read_text().splitlines()[0])
        recomputed = dict(entry)
        stored = recomputed.pop("sha")
        import hashlib

        expect = hashlib.sha256(
            json.dumps(recomputed, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        self.assertEqual(stored, expect)


if __name__ == "__main__":
    unittest.main()