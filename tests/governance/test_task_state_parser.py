"""Unit, negative-case, and CLI smoke tests for scripts/task_state_parser.py (T010)."""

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

from task_state_parser import (  # noqa: E402
    CANONICAL_STATES,
    normalize_task_state,
    parse_repository_tasks,
)


def _write_repo_fixture(
    root: Path,
    *,
    todo_text: str,
    backlog_text: str,
    active_files: dict[str, str],
) -> Path:
    (root / "tasks" / "active").mkdir(parents=True, exist_ok=True)
    (root / "tasks" / "TODO.md").write_text(todo_text, encoding="utf-8")
    (root / "tasks" / "BACKLOG.md").write_text(backlog_text, encoding="utf-8")
    for name, content in active_files.items():
        (root / "tasks" / "active" / name).write_text(content, encoding="utf-8")
    return root


class TaskStateParserLiveRepoTests(unittest.TestCase):
    def test_live_repository_parses_with_zero_errors(self) -> None:
        snapshot = parse_repository_tasks(REPO_ROOT)
        self.assertEqual(
            snapshot.errors,
            (),
            f"Unexpected parse errors on live repository: {snapshot.errors}",
        )
        summary = snapshot.summary_counts()
        self.assertGreaterEqual(summary["todo_total"], 30)
        self.assertGreaterEqual(summary["backlog_total"], 40)
        self.assertGreaterEqual(summary["active_records_total"], 18)

        # Verify P0 tasks and Islamic/Op/VitaGame tasks
        for tid in ("T001", "T002", "T003", "T004", "T005", "IS001", "IS010", "IS011", "OP001"):
            self.assertIn(tid, snapshot.tasks_by_id)
            self.assertEqual(snapshot.tasks_by_id[tid].effective_state, "DONE")

        self.assertIn("VG001", snapshot.tasks_by_id)
        self.assertEqual(snapshot.tasks_by_id["VG001"].effective_state, "READY")
        self.assertEqual(snapshot.tasks_by_id["VG001"].active_record.approval_status, "PENDING")

        self.assertIn("T010", snapshot.tasks_by_id)
        self.assertIn(snapshot.tasks_by_id["T010"].effective_state, CANONICAL_STATES)
        self.assertEqual(
            snapshot.tasks_by_id["T010"].active_record.classes,
            ("TOOL", "TEST", "DOC"),
        )
        self.assertEqual(
            snapshot.tasks_by_id["T010"].active_record.dependencies,
            ("T001", "T002", "T003", "T004", "T005"),
        )

    def test_backlog_fenced_code_blocks_do_not_leak_items(self) -> None:
        snapshot = parse_repository_tasks(REPO_ROOT)
        sections = {item.section for item in snapshot.backlog_items}
        self.assertIn("Phase A — Baseline & Audit", sections)
        self.assertIn("Phase D — Knowledge Engine", sections)
        self.assertNotIn("Phase C — Provider Orchestration", sections)
        for item in snapshot.backlog_items:
            self.assertNotIn("AUTO/FREE", item.raw_body)
            self.assertNotIn("Kilo utama", item.raw_body)

    def test_fenced_code_blocks_with_checkbox_like_lines_are_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = _write_repo_fixture(
                Path(tmpdir),
                todo_text="# TODO\n\n## P1\n```markdown\n- [ ] T999 Fake inside fence\n```\n- [ ] T010 Real item\n",
                backlog_text="# BACKLOG\n\n## Phase C\n```text\n- [ ] Fake backlog item\n```\n",
                active_files={"T010-real.md": "# T010 — Real\n\n**State:** READY\n"},
            )
            snapshot = parse_repository_tasks(root)
            self.assertEqual([item.task_id for item in snapshot.todo_items], ["T010"])
            self.assertEqual(snapshot.backlog_items, ())


class TaskStateParserEdgeAndNegativeTests(unittest.TestCase):
    def test_normalize_task_state_handles_variants_and_unknown(self) -> None:
        self.assertEqual(normalize_task_state("DONE"), "DONE")
        self.assertEqual(normalize_task_state("DONE (revisi T002-R1: DONE)"), "DONE")
        self.assertEqual(normalize_task_state("READY — awaiting human approval"), "READY")
        self.assertEqual(normalize_task_state("`active`"), "ACTIVE")
        self.assertEqual(normalize_task_state("blocked: missing dependency"), "BLOCKED")
        self.assertEqual(normalize_task_state("in_progress_custom"), "UNKNOWN")
        self.assertEqual(normalize_task_state(None), "UNKNOWN")

    def test_rejects_unknown_state_and_malformed_checkbox_and_duplicate_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = _write_repo_fixture(
                Path(tmpdir),
                todo_text=(
                    "# TODO\n\n"
                    "## P1\n"
                    "- [ ] T010 Valid item\n"
                    "- [~] T011 Broken checkbox\n"
                    "- [ ] T99 Missing digit id\n"
                ),
                backlog_text="# BACKLOG\n\n## Phase A\n- [ ] Backlog item\n",
                active_files={
                    "T010-first.md": (
                        "# T010 — First\n\n"
                        "**State:** MYSTERY\n"
                        "**Class:** `TOOL`\n"
                        "**Dependency:** none\n"
                    ),
                    "T010-dup.md": (
                        "# T010 — Duplicate\n\n"
                        "**State:** ACTIVE\n"
                        "**Class:** `TOOL`\n"
                    ),
                },
            )
            snapshot = parse_repository_tasks(root)
            codes = {issue.code for issue in snapshot.errors}
            self.assertIn("malformed-checkbox", codes)
            self.assertIn("malformed-task-id", codes)
            self.assertIn("invalid-state", codes)
            self.assertIn("duplicate-task-id", codes)

    def test_detects_todo_vs_active_state_mismatch_and_missing_ref(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = _write_repo_fixture(
                Path(tmpdir),
                todo_text=(
                    "# TODO\n\n"
                    "- [x] T010 Marked done in TODO (`tasks/active/T010-a.md`)\n"
                    "- [ ] T011 Marked open in TODO (`tasks/active/missing.md`)\n"
                ),
                backlog_text="# BACKLOG\n",
                active_files={
                    "T010-a.md": "# T010 — Active\n\n**State:** ACTIVE\n",
                    "T011-b.md": "# T011 — Done\n\n**Status:** DONE\n",
                },
            )
            snapshot = parse_repository_tasks(root)
            codes = [issue.code for issue in snapshot.errors]
            self.assertEqual(codes.count("state-mismatch"), 2)
            self.assertIn("missing-active-file-ref", codes)


class TaskStateParserCLISmokeTests(unittest.TestCase):
    def test_cli_json_and_strict_smoke_passes_on_live_repo(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "task_state_parser.py"), "--json", "--strict"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertIn("summary", payload)
        self.assertEqual(payload["summary"]["error_count"], 0)
        self.assertIn("T010", payload["tasks_by_id"])

    def test_cli_single_task_and_negative_strict_exit_code(self) -> None:
        single = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "task_state_parser.py"), "--task", "T005", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(single.returncode, 0, single.stderr)
        task_payload = json.loads(single.stdout)
        self.assertEqual(task_payload["effective_state"], "DONE")

        missing = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "task_state_parser.py"), "--task", "T999"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(missing.returncode, 0)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = _write_repo_fixture(
                Path(tmpdir),
                todo_text="# TODO\n- [x] T010 Mismatch\n",
                backlog_text="# BACKLOG\n",
                active_files={"T010-a.md": "# T010 — Active\n\n**State:** BLOCKED\n"},
            )
            strict_fail = subprocess.run(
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
            self.assertNotEqual(strict_fail.returncode, 0)


if __name__ == "__main__":
    unittest.main()
