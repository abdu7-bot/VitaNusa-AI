"""Tests for tolerant task-ID intake (T016).

Loose intake, canonical normalization: non-canonical IDs (e.g. VN-RECOVERY-003)
become warnings, not errors, so one string cannot red the whole chain.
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

import task_audit_log as audit  # noqa: E402
from task_state_parser import parse_active_task_file, parse_repository_tasks  # noqa: E402


def _write_repo(root: Path, active_files: dict[str, str]) -> Path:
    (root / "tasks" / "active").mkdir(parents=True, exist_ok=True)
    (root / "tasks" / "TODO.md").write_text("# TODO\n", encoding="utf-8")
    (root / "tasks" / "BACKLOG.md").write_text("# BACKLOG\n", encoding="utf-8")
    for name, content in active_files.items():
        (root / "tasks" / "active" / name).write_text(content, encoding="utf-8")
    return root


class TolerantParserIntakeTests(unittest.TestCase):
    def test_non_canonical_heading_accepted_with_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"VN-RECOVERY-003-frontend-boot-fix.md": "# VN-RECOVERY-003 — Boot Fix\n\n**State:** ACTIVE\n"},
            )
            record, issues = parse_active_task_file(
                root / "tasks" / "active" / "VN-RECOVERY-003-frontend-boot-fix.md", root
            )
            self.assertIsNotNone(record)
            self.assertEqual(record.task_id, "VN-RECOVERY-003")
            codes = {i.code for i in issues}
            self.assertIn("non-canonical-task-id", codes)
            self.assertNotIn("missing-task-id", codes)
            self.assertFalse(any(i.severity == "error" for i in issues))

    def test_truly_missing_id_still_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"no-id-here.md": "# Just a title\n\n**State:** ACTIVE\n"},
            )
            record, issues = parse_active_task_file(
                root / "tasks" / "active" / "no-id-here.md", root
            )
            self.assertIsNone(record)
            self.assertIn("missing-task-id", {i.code for i in issues})

    def test_strict_cli_passes_with_non_canonical_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"VN-RECOVERY-003-x.md": "# VN-RECOVERY-003 — X\n\n**State:** ACTIVE\n"},
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "task_state_parser.py"),
                    "--repo-root",
                    str(root),
                    "--strict",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)


class TolerantAuditVerifyTests(unittest.TestCase):
    def test_non_canonical_audit_log_skipped_not_raised(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audit_dir = root / "tasks" / "audit"
            audit_dir.mkdir(parents=True)
            # Invalid legacy audit log (non-canonical task_id, bogus chain).
            (audit_dir / "VN-RECOVERY-003.jsonl").write_text(
                json.dumps({"task_id": "VN-RECOVERY-003", "schema": "vitanusa.audit.v1"}) + "\n",
                encoding="utf-8",
            )
            # A valid canonical log must still verify.
            audit.append_audit_entry(
                task_id="T200", actor="x", role="implementer", action="claim",
                workspace="canonical", branch="main", task_class="TOOL",
                result="pass", repo_root=root,
            )
            results = audit.verify_all_audit_files(repo_root=root)
            self.assertIn("T200", results)
            self.assertNotIn("VN-RECOVERY-003", results)


if __name__ == "__main__":
    unittest.main()