"""Tests for task dependency checking (T011) in scripts/task_state_parser.py."""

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
    check_task_dependencies,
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


class TaskDependencyCheckTests(unittest.TestCase):
    def _codes(self, root: Path) -> set[str]:
        snapshot = parse_repository_tasks(root)
        return {issue.code for issue in check_task_dependencies(snapshot)}

    def test_missing_dependency_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"T010-a.md": _task_md("T010", "ACTIVE", "T999")},
            )
            self.assertIn("missing-dependency", self._codes(root))

    def test_self_dependency_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"T010-a.md": _task_md("T010", "ACTIVE", "T010")},
            )
            self.assertIn("self-dependency", self._codes(root))

    def test_circular_dependency_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {
                    "T010-a.md": _task_md("T010", "ACTIVE", "T011"),
                    "T011-a.md": _task_md("T011", "ACTIVE", "T010"),
                },
            )
            self.assertIn("circular-dependency", self._codes(root))

    def test_unsatisfied_dependency_is_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {
                    "T010-a.md": _task_md("T010", "ACTIVE", "T011"),
                    "T011-a.md": _task_md("T011", "READY", "none"),
                },
            )
            snapshot = parse_repository_tasks(root)
            issues = check_task_dependencies(snapshot)
            unsatisfied = [i for i in issues if i.code == "unsatisfied-dependency"]
            self.assertEqual(len(unsatisfied), 1)
            self.assertEqual(unsatisfied[0].severity, "warning")

    def test_satisfied_dependency_no_issue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {
                    "T010-a.md": _task_md("T010", "ACTIVE", "T011"),
                    "T011-a.md": _task_md("T011", "DONE", "none"),
                },
            )
            self.assertEqual(self._codes(root), set())

    def test_no_dependencies_no_issue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"T010-a.md": _task_md("T010", "ACTIVE", "none")},
            )
            self.assertEqual(self._codes(root), set())


class TaskDependencyCLITests(unittest.TestCase):
    def test_cli_check_deps_strict_fails_on_missing_dependency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"T010-a.md": _task_md("T010", "ACTIVE", "T999")},
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "task_state_parser.py"),
                    "--repo-root",
                    str(root),
                    "--check-deps",
                    "--strict",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("missing-dependency", proc.stdout)

    def test_cli_check_deps_json_includes_dependency_issues(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_repo(
                Path(tmp),
                {"T010-a.md": _task_md("T010", "ACTIVE", "T999")},
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "task_state_parser.py"),
                    "--repo-root",
                    str(root),
                    "--check-deps",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("dependency_issues", proc.stdout)


if __name__ == "__main__":
    unittest.main()