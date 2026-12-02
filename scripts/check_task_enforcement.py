#!/usr/bin/env python3
"""Machine-enforced task governance and audit-trail gate for CI and local verification (T005)."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from task_audit_log import (  # noqa: E402
    AuditLogError,
    DEFAULT_REPO_ROOT,
    read_and_verify_audit_file,
    verify_all_audit_files,
)

TASK_ID_FIND_RE = re.compile(r"\b((?:T|IS|VG|OP)\d{3}[A-Z]?)\b")
TASK_STATE_RE = re.compile(r"^\*\*(?:State|Status):\*\*\s*([A-Z]+)\b", re.MULTILINE)
TASK_CLASS_RE = re.compile(r"^\*\*Class:\*\*\s*`?([A-Z +]+)`?", re.MULTILINE)

SEPARATE_REVIEWER_CLASSES = frozenset({"TOOL", "CONFIG", "CI", "DEPLOY", "CODE", "ADR"})
ENFORCED_PATH_PREFIXES = (
    "backend/app/",
    ".github/workflows/",
    "render.yaml",
    "deploy/",
    "scripts/",
)


class EnforcementError(ValueError):
    """Raised when repository state, task audit trail, or commits violate governance rules."""


def _find_task_file(task_id: str, repo_root: Path) -> Path | None:
    for folder in ("tasks/active", "tasks/completed"):
        base = repo_root / folder
        if not base.is_dir():
            continue
        matches = sorted(base.glob(f"{task_id}-*.md"))
        if matches:
            return matches[0]
    return None


def _read_task_metadata(task_file: Path) -> tuple[str, set[str]]:
    text = task_file.read_text(encoding="utf-8")
    state_match = TASK_STATE_RE.search(text)
    class_match = TASK_CLASS_RE.search(text)
    state = state_match.group(1).strip() if state_match else "UNKNOWN"
    classes: set[str] = set()
    if class_match:
        classes = {tok.strip() for tok in class_match.group(1).split("+") if tok.strip()}
    return state, classes


def check_audit_logs_and_done_tasks(
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    verify_git: bool = False,
) -> tuple[int, int]:
    """Verify hash-chained audit logs and enforce validate+review gates on DONE tasks with logs."""

    try:
        logs = verify_all_audit_files(repo_root=repo_root, verify_git=verify_git)
    except AuditLogError as exc:
        raise EnforcementError(str(exc)) from exc

    checked_tasks = 0
    for task_id, entries in sorted(logs.items()):
        checked_tasks += 1
        task_file = _find_task_file(task_id, repo_root)
        if task_file is None:
            raise EnforcementError(f"audit log '{task_id}' has no matching task file in tasks/active or tasks/completed")

        state, classes = _read_task_metadata(task_file)
        if state != "DONE":
            continue

        has_passing_validation = any(
            entry["action"] == "validate" and entry["result"] == "pass"
            for entry in entries
        )
        if not has_passing_validation:
            raise EnforcementError(
                f"DONE task {task_id} audit log lacks a passing 'validate' entry"
            )

        implementers = {
            entry["actor"].strip()
            for entry in entries
            if entry["action"] == "implement" and entry["actor"].strip()
        }
        passing_reviews = [
            entry
            for entry in entries
            if entry["action"] == "review" and entry["result"] == "pass"
        ]
        if not passing_reviews:
            raise EnforcementError(
                f"DONE task {task_id} audit log lacks a passing 'review' entry"
            )

        if classes.intersection(SEPARATE_REVIEWER_CLASSES) and implementers:
            has_distinct_reviewer = any(
                (entry.get("reviewer") or entry["actor"]).strip() not in implementers
                for entry in passing_reviews
            )
            if not has_distinct_reviewer:
                raise EnforcementError(
                    f"DONE task {task_id} ({'+'.join(sorted(classes))}) requires a separate reviewer distinct from implementer(s)"
                )

    return len(logs), sum(len(v) for v in logs.values())


def _is_enforced_path(path: str) -> bool:
    return any(path == prefix or path.startswith(prefix) for prefix in ENFORCED_PATH_PREFIXES)


def _git_lines(repo_root: Path, *args: str) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise EnforcementError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return [line for line in proc.stdout.splitlines() if line.strip()]


def check_commit_traceability(
    commit_spec: str,
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
) -> int:
    """Verify commits touching enforced paths carry a valid Task ID with an existing task record."""

    if ".." in commit_spec:
        revs = _git_lines(repo_root, "rev-list", "--no-merges", commit_spec)
    else:
        revs = _git_lines(repo_root, "rev-parse", commit_spec)

    checked = 0
    for rev in revs:
        files = _git_lines(repo_root, "diff-tree", "--no-commit-id", "--name-only", "-r", rev)
        if not any(_is_enforced_path(path) for path in files):
            continue
        checked += 1
        subjects = _git_lines(repo_root, "show", "-s", "--format=%s", rev)
        subject = subjects[0] if subjects else ""
        ids = TASK_ID_FIND_RE.findall(subject)
        if not ids:
            raise EnforcementError(
                f"commit {rev[:8]} ('{subject}') modifies enforced paths without a Task ID (e.g. T005, IS011, OP001)"
            )
        if not any(_find_task_file(tid, repo_root) is not None for tid in ids):
            raise EnforcementError(
                f"commit {rev[:8]} references unknown Task ID(s) {ids} with no task file in tasks/active or tasks/completed"
            )
    return checked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enforce autonomous task governance and audit trails.")
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--verify-git", action="store_true")
    parser.add_argument("--check-head", action="store_true")
    parser.add_argument("--git-range", default=None)
    parser.add_argument("--strict", action="store_true", help="Alias confirming strict fail-closed verification")
    args = parser.parse_args(argv)

    try:
        log_count, entry_count = check_audit_logs_and_done_tasks(
            repo_root=args.repo_root,
            verify_git=args.verify_git or bool(args.check_head),
        )
        commits_checked = 0
        if args.git_range:
            commits_checked = check_commit_traceability(args.git_range, repo_root=args.repo_root)
        elif args.check_head:
            commits_checked = check_commit_traceability("HEAD", repo_root=args.repo_root)
        print(
            f"Task enforcement passed: audit_logs={log_count} entries={entry_count} enforced_commits_checked={commits_checked}"
        )
        return 0
    except EnforcementError as exc:
        print(f"Task enforcement failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
