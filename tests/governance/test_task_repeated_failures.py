"""Tests for repeated-failure stop-condition escalation (T014).

Verifies the detector ESCALATES to the log (warning) and never hard-stops.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_task_enforcement as enforcer  # noqa: E402
import task_audit_log as audit  # noqa: E402


def _fail_entry(action: str, note: str, timestamp: str) -> str:
    return json.dumps(
        {"task_id": "T100", "action": action, "result": "fail", "note": note, "timestamp": timestamp}
    )


def _write_audit(root: Path, lines: list[str]) -> Path:
    audit_dir = root / "tasks" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    (audit_dir / "T100.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


class RepeatedFailureEscalationTests(unittest.TestCase):
    def test_three_identical_failures_in_window_escalates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_audit(
                Path(tmp),
                [
                    _fail_entry("implement", "boom", "2026-12-02T09:00:00+00:00"),
                    _fail_entry("implement", "boom", "2026-12-02T09:00:05+00:00"),
                    _fail_entry("implement", "boom", "2026-12-02T09:00:09+00:00"),
                ],
            )
            escalations = enforcer.check_repeated_failures(repo_root=root, threshold=3)
            self.assertEqual(len(escalations), 1)
            self.assertIn("escalate to human review", escalations[0])
            self.assertIn("not a hard stop", escalations[0])

    def test_two_identical_failures_no_escalation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_audit(
                Path(tmp),
                [
                    _fail_entry("implement", "boom", "2026-12-02T09:00:00+00:00"),
                    _fail_entry("implement", "boom", "2026-12-02T09:00:05+00:00"),
                ],
            )
            self.assertEqual(enforcer.check_repeated_failures(repo_root=root, threshold=3), ())

    def test_failures_outside_window_no_escalation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_audit(
                Path(tmp),
                [
                    _fail_entry("implement", "boom", "2026-12-02T09:00:00+00:00"),
                    _fail_entry("implement", "boom", "2026-12-02T09:00:05+00:00"),
                    _fail_entry("implement", "boom", "2026-12-02T09:05:00+00:00"),
                ],
            )
            self.assertEqual(
                enforcer.check_repeated_failures(
                    repo_root=root, threshold=3, window_seconds=60
                ),
                (),
            )

    def test_different_notes_no_escalation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_audit(
                Path(tmp),
                [
                    _fail_entry("implement", "boom-a", "2026-12-02T09:00:00+00:00"),
                    _fail_entry("implement", "boom-b", "2026-12-02T09:00:05+00:00"),
                    _fail_entry("implement", "boom-c", "2026-12-02T09:00:09+00:00"),
                ],
            )
            self.assertEqual(enforcer.check_repeated_failures(repo_root=root, threshold=3), ())


class RepeatedFailureCLITests(unittest.TestCase):
    def test_cli_check_failures_escalates_but_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tasks" / "active").mkdir(parents=True)
            (root / "tasks" / "TODO.md").write_text("# TODO\n", encoding="utf-8")
            (root / "tasks" / "BACKLOG.md").write_text("# BACKLOG\n", encoding="utf-8")
            (root / "tasks" / "active" / "T100-sample.md").write_text(
                "# T100 — Sample\n\n**State:** DONE\n**Class:** `TOOL`\n", encoding="utf-8"
            )
            # Schema-valid audit log: a passing validate + separate review, plus
            # three identical failing validate entries that must escalate.
            audit.append_audit_entry(
                task_id="T100", actor="impl", role="implementer", action="claim",
                workspace="canonical", branch="main", task_class="TOOL",
                result="pass", repo_root=root,
            )
            audit.append_audit_entry(
                task_id="T100", actor="impl", role="implementer", action="validate",
                workspace="canonical", branch="main", task_class="TOOL",
                result="pass", validation={"status": "ok"}, repo_root=root,
            )
            audit.append_audit_entry(
                task_id="T100", actor="independent", role="reviewer", action="review",
                workspace="canonical", branch="main", task_class="TOOL",
                result="pass", reviewer="independent", repo_root=root,
            )
            for _ in range(3):
                audit.append_audit_entry(
                    task_id="T100", actor="impl", role="implementer", action="validate",
                    workspace="canonical", branch="main", task_class="TOOL",
                    result="fail", validation={"status": "fail"}, note="boom",
                    repo_root=root,
                )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "check_task_enforcement.py"),
                    "--repo-root",
                    str(root),
                    "--check-failures",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            # Escalation is log-only: exit code stays 0 (no hard stop).
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("ESCALATION:", proc.stdout)


if __name__ == "__main__":
    unittest.main()