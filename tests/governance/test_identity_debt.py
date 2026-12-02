"""Tests for the identity-debt ledger (generic non-canonical-ID governance)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import identity_debt as debt  # noqa: E402


class OpenAndDedupTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_open_creates_genesis_chain(self) -> None:
        entry = debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit", "ref": "abc"}, repo_root=self.root)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["prev_sha"], "GENESIS")
        self.assertEqual(entry["status"], "open")
        self.assertEqual(len(entry["sha"]), 64)

    def test_second_open_dedups(self) -> None:
        debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root)
        again = debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root)
        self.assertIsNone(again)
        state = debt.verify_identity_debt(self.root)
        self.assertEqual(state["entry_count"], 1)


class VerifyTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_chain_detects_tampering(self) -> None:
        debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root)
        path = self.root / "tasks" / "audit" / "identity-debt.jsonl"
        lines = path.read_text().splitlines()
        obj = json.loads(lines[0])
        obj["non_canonical_id"] = "TAMPERED"
        path.write_text(json.dumps(obj) + "\n", encoding="utf-8")
        state = debt.verify_identity_debt(self.root)
        self.assertFalse(state["chain_ok"])

    def test_overdue_detection(self) -> None:
        past = datetime.now(timezone.utc) - timedelta(hours=48)
        entry = debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root)
        path = self.root / "tasks" / "audit" / "identity-debt.jsonl"
        obj = json.loads(path.read_text().splitlines()[0])
        obj["deadline"] = past.isoformat()
        obj["sha"] = debt._canonical_sha(obj)
        path.write_text(json.dumps(obj) + "\n", encoding="utf-8")
        state = debt.verify_identity_debt(self.root)
        self.assertEqual(len(state["overdue"]), 1)
        self.assertEqual(state["overdue"][0]["id"], entry["id"])


class CloseTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_close_requires_authorization(self) -> None:
        entry = debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root)
        with self.assertRaises(PermissionError):
            debt.close_identity_debt(entry["id"], "done", "kilo-1", ["kilo-1"], repo_root=self.root)

    def test_close_with_dual_signoff(self) -> None:
        entry = debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root)
        closed = debt.close_identity_debt(
            entry["id"], "normalized", "owner", ["owner-key", "reviewer-key"], repo_root=self.root
        )
        self.assertEqual(closed["status"], "closed")
        self.assertTrue(closed["signoffs"])
        state = debt.verify_identity_debt(self.root)
        self.assertEqual(state["open"], [])

    def test_close_with_owner_token(self) -> None:
        entry = debt.open_identity_debt("VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root)
        token = self.root / "tasks" / "audit" / debt.OWNER_TOKEN_NAME
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text("owner", encoding="utf-8")
        closed = debt.close_identity_debt(entry["id"], "normalized", "owner", [], repo_root=self.root)
        self.assertEqual(closed["status"], "closed")

    def test_close_unknown_debt(self) -> None:
        with self.assertRaises(ValueError):
            debt.close_identity_debt("debt-20200101-001", "x", "owner", ["a", "b"], repo_root=self.root)


class SelfCloseGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_opener_cannot_close_own_debt_even_with_token(self) -> None:
        entry = debt.open_identity_debt(
            "VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root, opened_by="kilo-1"
        )
        token = self.root / "tasks" / "audit" / debt.OWNER_TOKEN_NAME
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text("owner", encoding="utf-8")
        with self.assertRaises(PermissionError):
            debt.close_identity_debt(entry["id"], "x", "KILO-1", [], repo_root=self.root)

    def test_other_actor_can_close_with_token(self) -> None:
        entry = debt.open_identity_debt(
            "VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root, opened_by="kilo-1"
        )
        token = self.root / "tasks" / "audit" / debt.OWNER_TOKEN_NAME
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text("owner", encoding="utf-8")
        closed = debt.close_identity_debt(entry["id"], "normalized", "owner", [], repo_root=self.root)
        self.assertEqual(closed["status"], "closed")

    def test_opened_by_defaults_from_triggered_by_actor(self) -> None:
        entry = debt.open_identity_debt(
            "VN-RECOVERY-003", {"type": "commit", "actor": "kilo-1"}, repo_root=self.root
        )
        self.assertEqual(entry["opened_by"], "kilo-1")

    def test_verify_reports_self_closed_anomaly(self) -> None:
        entry = debt.open_identity_debt(
            "VN-RECOVERY-003", {"type": "commit"}, repo_root=self.root, opened_by="kilo-1"
        )
        # Simulate an illegal self-close already in the chain.
        path = self.root / "tasks" / "audit" / "identity-debt.jsonl"
        lines = path.read_text().splitlines()
        base = json.loads(lines[0])
        close_entry = {
            "id": f"{entry['id']}-close",
            "prev_sha": base["sha"],
            "refers_to": entry["id"],
            "status": "closed",
            "closed_at": "2026-12-02T00:00:00+00:00",
            "closed_by": "kilo-1",
            "close_reason": "illegal",
            "signoffs": [],
            "original_deadline": base["deadline"],
            "overdue": False,
        }
        close_entry["sha"] = debt._canonical_sha(close_entry)
        path.write_text("\n".join(lines + [json.dumps(close_entry)]) + "\n", encoding="utf-8")
        state = debt.verify_identity_debt(self.root)
        self.assertEqual(len(state["self_closed"]), 1)


if __name__ == "__main__":
    unittest.main()