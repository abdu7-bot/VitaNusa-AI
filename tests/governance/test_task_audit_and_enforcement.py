#!/usr/bin/env python3
"""Tests for hash-chained autonomous task audit log and CI enforcement gate (T005)."""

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


class TaskAuditAndEnforcementTests(unittest.TestCase):
    def _init_git_repo(self, root: Path) -> None:
        for cmd in (
            ("git", "init"),
            ("git", "config", "user.name", "Test Owner"),
            ("git", "config", "user.email", "owner@example.org"),
        ):
            subprocess.run(cmd, cwd=root, check=True, capture_output=True)

    def _create_done_task_record(self, root: Path, task_id: str, task_class: str = "TOOL + TEST") -> None:
        task_path = root / "tasks" / "active" / f"{task_id}-sample.md"
        task_path.parent.mkdir(parents=True, exist_ok=True)
        task_path.write_text(
            f"# {task_id} — Sample\n\n**State:** DONE\n**Class:** `{task_class}`\n",
            encoding="utf-8",
        )

    def test_append_verify_and_tamper_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            e1 = audit.append_audit_entry(
                task_id="T005",
                actor="agent-a",
                role="implementer",
                action="claim",
                workspace="canonical",
                branch="main",
                task_class="TOOL + TEST",
                result="pass",
                repo_root=root,
            )
            e2 = audit.append_audit_entry(
                task_id="T005",
                actor="agent-a",
                role="implementer",
                action="validate",
                workspace="canonical",
                branch="main",
                task_class="TOOL + TEST",
                result="pass",
                validation={"command": "unittest", "passed": 5},
                repo_root=root,
            )
            self.assertEqual(e1["prev_entry_sha256"], audit.GENESIS_HASH)
            self.assertEqual(e2["prev_entry_sha256"], e1["entry_sha256"])

            path = audit.audit_file_path("T005", repo_root=root)
            loaded = audit.read_and_verify_audit_file(path, expected_task_id="T005")
            self.assertEqual(len(loaded), 2)

            # Tampering a field without updating SHA breaks verification.
            tampered = dict(loaded[1])
            tampered["note"] = "tampered"
            lines = path.read_text(encoding="utf-8").splitlines()
            lines[1] = json.dumps(tampered)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(audit.AuditLogError):
                audit.read_and_verify_audit_file(path, expected_task_id="T005")

    def test_secrets_and_missing_conditional_fields_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(audit.AuditLogError):
                audit.append_audit_entry(
                    task_id="T005",
                    actor="agent-a",
                    role="implementer",
                    action="claim",
                    workspace="canonical",
                    branch="main",
                    task_class="TOOL",
                    result="pass",
                    note="Bearer sk_live_supersecret_token_value",
                    repo_root=root,
                )
            with self.assertRaises(audit.AuditLogError):
                audit.append_audit_entry(
                    task_id="T005",
                    actor="agent-a",
                    role="reviewer",
                    action="review",
                    workspace="canonical",
                    branch="main",
                    task_class="TOOL",
                    result="pass",
                    reviewer=None,
                    repo_root=root,
                )

    def test_enforcement_requires_validate_and_separate_reviewer_for_done_tool_task(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_done_task_record(root, "T099", "TOOL + TEST")

            audit.append_audit_entry(
                task_id="T099",
                actor="impl-agent",
                role="implementer",
                action="implement",
                workspace="canonical",
                branch="main",
                task_class="TOOL + TEST",
                result="pass",
                commit_sha="1234567",
                repo_root=root,
            )
            audit.append_audit_entry(
                task_id="T099",
                actor="impl-agent",
                role="implementer",
                action="validate",
                workspace="canonical",
                branch="main",
                task_class="TOOL + TEST",
                result="pass",
                validation={"unittest": "ok"},
                repo_root=root,
            )

            # Missing review -> fail.
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)

            # Self-review by implementer on TOOL task -> fail.
            audit.append_audit_entry(
                task_id="T099",
                actor="impl-agent",
                role="reviewer",
                action="review",
                workspace="canonical",
                branch="main",
                task_class="TOOL + TEST",
                result="pass",
                reviewer="impl-agent",
                repo_root=root,
            )
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)

            # Separate reviewer -> pass.
            audit.append_audit_entry(
                task_id="T099",
                actor="independent-reviewer",
                role="reviewer",
                action="review",
                workspace="canonical",
                branch="main",
                task_class="TOOL + TEST",
                result="pass",
                reviewer="independent-reviewer",
                repo_root=root,
            )
            log_cnt, entry_cnt = enforcer.check_audit_logs_and_done_tasks(repo_root=root)
            self.assertEqual((log_cnt, entry_cnt), (1, 4))

    def test_commit_traceability_rejects_untracked_commit_on_enforced_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._init_git_repo(root)
            (root / "README.md").write_text("init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "chore: init"], cwd=root, check=True, capture_output=True)

            # Valid commit with Task ID and existing task file passes.
            self._create_done_task_record(root, "T010", "TOOL")
            (root / "scripts").mkdir(exist_ok=True)
            (root / "scripts" / "ok.py").write_text("print('ok')\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "feat(tool): add ok helper (T010)"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            self.assertEqual(enforcer.check_commit_traceability("HEAD", repo_root=root), 1)

            # Unattributed commit touching scripts/ fails enforcement.
            (root / "scripts" / "rogue.py").write_text("print('rogue')\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "quick tweak without task id"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_commit_traceability("HEAD", repo_root=root)


if __name__ == "__main__":
    unittest.main()
