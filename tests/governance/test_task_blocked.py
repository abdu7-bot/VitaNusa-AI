"""Tests for failure/blocked handling (T013) in scripts/task_state_parser.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from task_state_parser import (  # noqa: E402
    check_blocked_handling,
    parse_repository_tasks,
)


def _task_md(task_id: str, state: str, deps: str) -> str:
    return f"# {task_id} — Sample\n\n**State:** {state}\n**Class:** `TOOL`\n**Dependency:** {deps}\n"


def _write_repo(root: Path, active_files: dict[str, str]) -> Path:
    (root / "tasks" / "active").mkdir(parents=True, exist_ok=True)
    (root / "tasks" / "TODO.md").write_text("# TODO\n", encoding="utf-8")
    (root / "tasks" / "BACKLOG.md").write_text("# BACKLOG\n", encoding="utf-8")
    for name, content in active_files.items():
        (root / "tasks" / "active" / name).write_text(content, encoding="utf-8")
    return root


class BlockedHandlingTests(unittest.TestCase):
    def _codes(self, root: Path) -> set[str]:
        snapshot = parse_repository_tasks(root)
        return {issue.code for issue in check_blocked_handling(snapshot)}

    def test_blocked_without_dependency_warns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(Path(tmp), {"T010-a.md": _task_md("T010", "BLOCKED", "none")})
            snapshot = parse_repository_tasks(root)
            issues = check_blocked_handling(snapshot)
            self.assertEqual(len(issues), 1)
            self.assertEqual(issues[0].code, "blocked-without-dependency")
            self.assertEqual(issues[0].severity, "warning")

    def test_blocked_with_dependency_no_issue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {
                    "T010-a.md": _task_md("T010", "BLOCKED", "T011"),
                    "T011-a.md": _task_md("T011", "ACTIVE", "none"),
                },
            )
            self.assertEqual(self._codes(root), set())

    def test_non_blocked_tasks_no_issue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {
                    "T010-a.md": _task_md("T010", "ACTIVE", "none"),
                    "T011-a.md": _task_md("T011", "DONE", "none"),
                },
            )
            self.assertEqual(self._codes(root), set())


class BlockedHandlingCLITests(unittest.TestCase):
    def test_cli_check_blocked_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(Path(tmp), {"T010-a.md": _task_md("T010", "BLOCKED", "none")})
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "task_state_parser.py"),
                    "--repo-root",
                    str(root),
                    "--check-blocked",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("blocked-without-dependency", proc.stdout)


if __name__ == "__main__":
    unittest.main()