#!/usr/bin/env python3
"""Tests for hash-chained autonomous task audit log and CI enforcement gate (T005/T006)."""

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

    def _create_done_task_record(
        self,
        root: Path,
        task_id: str,
        task_class: str = "TOOL + TEST",
        *,
        approval: str | None = None,
        claimed_files: str | None = None,
        state: str = "DONE",
    ) -> None:
        task_path = root / "tasks" / "active" / f"{task_id}-sample.md"
        task_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            f"# {task_id} — Sample",
            "",
            f"**State:** {state}",
            f"**Class:** `{task_class}`",
        ]
        if claimed_files is not None:
            lines.append(f"**Claimed files:** {claimed_files}")
        if approval is not None:
            lines.append(f"**Approval:** {approval}")
        task_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _append_impl_validate_review(
        self,
        root: Path,
        task_id: str,
        task_class: str,
        *,
        implementer: str = "impl-agent",
        reviewer: str = "independent-reviewer",
    ) -> None:
        audit.append_audit_entry(
            task_id=task_id,
            actor=implementer,
            role="implementer",
            action="implement",
            workspace="canonical",
            branch="main",
            task_class=task_class,
            result="pass",
            commit_sha="1234567",
            repo_root=root,
        )
        audit.append_audit_entry(
            task_id=task_id,
            actor=implementer,
            role="implementer",
            action="validate",
            workspace="canonical",
            branch="main",
            task_class=task_class,
            result="pass",
            validation={"unittest": "ok"},
            repo_root=root,
        )
        audit.append_audit_entry(
            task_id=task_id,
            actor=reviewer,
            role="reviewer",
            action="review",
            workspace="canonical",
            branch="main",
            task_class=task_class,
            result="pass",
            reviewer=reviewer,
            repo_root=root,
        )

    def _append_human_approval(
        self,
        root: Path,
        task_id: str,
        task_class: str,
        *,
        approver: str = "Human Owner",
        actor: str = "human-owner",
    ) -> None:
        audit.append_audit_entry(
            task_id=task_id,
            actor=actor,
            role="human",
            action="approve",
            workspace="canonical",
            branch="main",
            task_class=task_class,
            result="pass",
            approval={"approver": approver, "date": "2026-12-02T09:29:48+07:00"},
            repo_root=root,
        )

    # ------------------------------------------------------------------
    # T005 baseline: append/verify/tamper + secret rejection
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # T005 baseline: DONE task requires validate + separate reviewer
    # ------------------------------------------------------------------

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
            log_cnt, entry_cnt, human_reviewed, agent_reviewed = (
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)
            )
            self.assertEqual((log_cnt, entry_cnt), (1, 4))
            # "independent-reviewer" is classified as an internal agent reviewer.
            self.assertEqual((human_reviewed, agent_reviewed), (0, 1))

    # ------------------------------------------------------------------
    # T005 baseline: commit traceability on enforced paths
    # ------------------------------------------------------------------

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

    def test_implementation_commit_sha_validated_by_verifier(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._init_git_repo(root)
            (root / "README.md").write_text("init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "chore: init (T010)"], cwd=root, check=True, capture_output=True)
            impl_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
            ).stdout.strip()

            audit.append_audit_entry(
                task_id="T010",
                actor="impl-agent",
                role="implementer",
                action="implement",
                workspace="canonical",
                branch="main",
                task_class="CODE",
                result="pass",
                commit_sha=impl_sha,
                implementation_commit_sha=impl_sha,
                repo_root=root,
            )
            # Existing implementation commit validates.
            audit.verify_all_audit_files(repo_root=root, verify_git=True)

            # A bogus implementation SHA is rejected by the verifier.
            audit.append_audit_entry(
                task_id="T010",
                actor="impl-agent",
                role="implementer",
                action="implement",
                workspace="canonical",
                branch="main",
                task_class="CODE",
                result="pass",
                commit_sha=impl_sha,
                implementation_commit_sha="deadbeef",
                repo_root=root,
            )
            with self.assertRaises(audit.AuditLogError):
                audit.verify_all_audit_files(repo_root=root, verify_git=True)

    # ------------------------------------------------------------------
    # T006: enforced path coverage
    # ------------------------------------------------------------------

    def test_enforced_path_coverage(self) -> None:
        enforced = [
            "backend/app/main.py",
            "backend/app/policies/base.py",
            "assets/js/main.js",
            "index.html",
            "service-worker.js",
            "firestore.rules",
            "storage.rules",
            "firebase.json",
            ".github/workflows/ci.yml",
            "render.yaml",
            ".replit",
            "deploy/docker-compose.yml",
            "scripts/check_task_enforcement.py",
            "package.json",
            "package-lock.json",
            "pyproject.toml",
            "vite.config.js",
            "backend/requirements.txt",
            "backend/requirements-dev.txt",
        ]
        for path in enforced:
            self.assertTrue(
                enforcer._is_enforced_path(path),
                msg=f"expected '{path}' to be an enforced path",
            )

        not_enforced = [
            "README.md",
            "docs/architecture/BASELINE.md",
            "tasks/TODO.md",
            "tests/governance/test_task_audit_and_enforcement.py",
            "admin/index.html",
        ]
        for path in not_enforced:
            self.assertFalse(
                enforcer._is_enforced_path(path),
                msg=f"expected '{path}' to NOT be an enforced path",
            )

    # ------------------------------------------------------------------
    # T006: DONE CODE/CONFIG/CI/DEPLOY/ADR tasks require human approval
    # ------------------------------------------------------------------

    def test_done_code_task_requires_human_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_done_task_record(root, "T098", "CODE")
            self._append_impl_validate_review(root, "T098", "CODE")

            # No Approval: APPROVED on task file -> fail.
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)

            # Add Approval: APPROVED to task file but no human approve audit entry -> fail.
            self._create_done_task_record(root, "T098", "CODE", approval="APPROVED")
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)

            # Add a passing human approve entry -> pass.
            self._append_human_approval(root, "T098", "CODE")
            log_cnt, entry_cnt, human_reviewed, agent_reviewed = (
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)
            )
            self.assertEqual((log_cnt, entry_cnt), (1, 4))

    def test_done_code_task_rejects_bot_approver(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_done_task_record(root, "T097", "CODE", approval="APPROVED")
            self._append_impl_validate_review(root, "T097", "CODE")
            self._append_human_approval(
                root, "T097", "CODE", approver="github-actions[bot]", actor="ci-bot"
            )
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)

    # ------------------------------------------------------------------
    # T006: commit traceability honours Claimed files (strict)
    # ------------------------------------------------------------------

    def test_commit_traceability_rejects_file_outside_claimed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._init_git_repo(root)
            (root / "README.md").write_text("init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "chore: init"], cwd=root, check=True, capture_output=True)

            self._create_done_task_record(
                root, "T011", "TOOL", claimed_files="`scripts/ok.py`"
            )
            (root / "scripts").mkdir(exist_ok=True)
            (root / "scripts" / "ok.py").write_text("print('ok')\n", encoding="utf-8")
            (root / "scripts" / "extra.py").write_text("print('extra')\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "feat(tool): add helpers (T011)"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_commit_traceability("HEAD", repo_root=root, strict=True)

    def test_commit_traceability_strict_requires_claimed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._init_git_repo(root)
            (root / "README.md").write_text("init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "chore: init"], cwd=root, check=True, capture_output=True)

            # Task without Claimed files, non-strict passes, strict fails.
            self._create_done_task_record(root, "T012", "TOOL")
            (root / "scripts").mkdir(exist_ok=True)
            (root / "scripts" / "ok.py").write_text("print('ok')\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "feat(tool): add ok (T012)"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            self.assertEqual(enforcer.check_commit_traceability("HEAD", repo_root=root), 1)
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_commit_traceability("HEAD", repo_root=root, strict=True)

    # ------------------------------------------------------------------
    # T006: bot reviewer rejection + agent/human review classification
    # ------------------------------------------------------------------

    def test_bot_reviewer_identity_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_done_task_record(root, "T096", "TOOL + TEST")
            self._append_impl_validate_review(
                root, "T096", "TOOL + TEST", reviewer="github-actions[bot]"
            )
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)

    def test_classify_reviewer_kind(self) -> None:
        self.assertEqual(enforcer._classify_reviewer_kind("independent-reviewer"), "agent")
        self.assertEqual(enforcer._classify_reviewer_kind("copilot"), "agent")
        self.assertEqual(enforcer._classify_reviewer_kind("github-actions[bot]"), "agent")
        self.assertEqual(enforcer._classify_reviewer_kind("John Doe"), "human_or_external")
        self.assertEqual(enforcer._classify_reviewer_kind("Dr. Ahmad"), "human_or_external")

    def test_human_vs_agent_review_counting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Human-reviewed TOOL task.
            self._create_done_task_record(root, "T100", "TOOL + TEST")
            self._append_impl_validate_review(
                root, "T100", "TOOL + TEST", reviewer="Dr. Ahmad"
            )
            # Agent-reviewed TOOL task.
            self._create_done_task_record(root, "T101", "TOOL + TEST")
            self._append_impl_validate_review(
                root, "T101", "TOOL + TEST", reviewer="independent-reviewer"
            )
            _, _, human_reviewed, agent_reviewed = (
                enforcer.check_audit_logs_and_done_tasks(repo_root=root)
            )
            self.assertEqual((human_reviewed, agent_reviewed), (1, 1))

    # ------------------------------------------------------------------
    # T006: --require-human-reviewer gate
    # ------------------------------------------------------------------

    def test_require_human_reviewer_rejects_agent_only_review(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_done_task_record(root, "T102", "TOOL + TEST")
            self._append_impl_validate_review(
                root, "T102", "TOOL + TEST", reviewer="independent-reviewer"
            )
            # Without the flag, agent-only review passes.
            enforcer.check_audit_logs_and_done_tasks(repo_root=root)
            # With the flag, agent-only review fails.
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(
                    repo_root=root, require_human_reviewer=True
                )

    def test_require_test_evidence_rejects_validate_without_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_done_task_record(root, "T103", "TOOL + TEST")
            audit.append_audit_entry(
                task_id="T103", actor="impl", role="implementer", action="implement",
                workspace="canonical", branch="main", task_class="TOOL + TEST",
                result="pass", commit_sha="1234567", repo_root=root,
            )
            # validate WITHOUT a passing status in its validation evidence
            audit.append_audit_entry(
                task_id="T103", actor="impl", role="implementer", action="validate",
                workspace="canonical", branch="main", task_class="TOOL + TEST",
                result="pass", validation={"note": "no status"}, repo_root=root,
            )
            audit.append_audit_entry(
                task_id="T103", actor="independent-reviewer", role="reviewer", action="review",
                workspace="canonical", branch="main", task_class="TOOL + TEST",
                result="pass", reviewer="independent-reviewer", repo_root=root,
            )
            # Without the flag, a validate entry without status:ok still passes.
            enforcer.check_audit_logs_and_done_tasks(repo_root=root)
            # With the flag, it fails.
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_audit_logs_and_done_tasks(
                    repo_root=root, require_test_evidence=True
                )
            # Adding a validate entry with status:ok satisfies the gate.
            audit.append_audit_entry(
                task_id="T103", actor="impl", role="implementer", action="validate",
                workspace="canonical", branch="main", task_class="TOOL + TEST",
                result="pass", validation={"status": "ok"}, repo_root=root,
            )
            enforcer.check_audit_logs_and_done_tasks(
                repo_root=root, require_test_evidence=True
            )

    # ------------------------------------------------------------------
    # T006: task-state consistency integration
    # ------------------------------------------------------------------

    def test_task_state_consistency_detects_todo_active_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tasks" / "active").mkdir(parents=True)
            (root / "tasks" / "BACKLOG.md").write_text(
                "# BACKLOG\n\n## Phase A\n\n- [ ] Some backlog item\n",
                encoding="utf-8",
            )
            (root / "tasks" / "TODO.md").write_text(
                "# TODO\n\n## P0\n\n- [x] T200 Done task (`tasks/active/T200-sample.md`)\n",
                encoding="utf-8",
            )
            (root / "tasks" / "active" / "T200-sample.md").write_text(
                "# T200 — Sample\n\n**State:** ACTIVE\n**Class:** `TOOL`\n",
                encoding="utf-8",
            )
            with self.assertRaises(enforcer.EnforcementError):
                enforcer.check_task_state_consistency(repo_root=root)

    def test_task_state_consistency_passes_on_consistent_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tasks" / "active").mkdir(parents=True)
            (root / "tasks" / "BACKLOG.md").write_text(
                "# BACKLOG\n\n## Phase A\n\n- [ ] Some backlog item\n",
                encoding="utf-8",
            )
            (root / "tasks" / "TODO.md").write_text(
                "# TODO\n\n## P0\n\n- [x] T201 Done task (`tasks/active/T201-sample.md`)\n",
                encoding="utf-8",
            )
            (root / "tasks" / "active" / "T201-sample.md").write_text(
                "# T201 — Sample\n\n**State:** DONE\n**Class:** `TOOL`\n",
                encoding="utf-8",
            )
            self.assertEqual(enforcer.check_task_state_consistency(repo_root=root), 0)


if __name__ == "__main__":
    unittest.main()
