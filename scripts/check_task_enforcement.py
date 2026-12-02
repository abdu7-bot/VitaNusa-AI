#!/usr/bin/env python3
"""Machine-enforced task governance, approval, scope, and audit-trail gate (T005/T006)."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from task_audit_log import (  # noqa: E402
    AuditLogError,
    DEFAULT_REPO_ROOT,
    verify_all_audit_files,
)
from task_state_parser import (  # noqa: E402
    ActiveTaskRecord,
    parse_active_task_file,
    parse_repository_tasks,
)
from identity_debt import verify_identity_debt  # noqa: E402

TASK_ID_FIND_RE = re.compile(r"\b((?:T|IS|VG|OP)\d{3}[A-Z]?)\b")

SEPARATE_REVIEWER_CLASSES = frozenset({"TOOL", "CONFIG", "CI", "DEPLOY", "CODE", "ADR"})
HUMAN_APPROVAL_CLASSES = frozenset({"CODE", "CONFIG", "CI", "DEPLOY", "ADR"})

ENFORCED_DIR_PREFIXES: dict[str, frozenset[str]] = {
    "backend/app/": frozenset({"CODE"}),
    "assets/": frozenset({"CODE"}),
    ".github/workflows/": frozenset({"CI"}),
    "deploy/": frozenset({"DEPLOY"}),
    "scripts/": frozenset({"TOOL", "CODE"}),
}

ENFORCED_EXACT_PATHS: dict[str, frozenset[str]] = {
    "render.yaml": frozenset({"DEPLOY"}),
    ".replit": frozenset({"DEPLOY"}),
    "service-worker.js": frozenset({"CODE"}),
    "firebase.json": frozenset({"CODE", "CONFIG"}),
    "firestore.rules": frozenset({"CODE"}),
    "storage.rules": frozenset({"CODE"}),
    "package.json": frozenset({"CONFIG"}),
    "package-lock.json": frozenset({"CONFIG"}),
    "pyproject.toml": frozenset({"CONFIG"}),
    "vite.config.js": frozenset({"CONFIG"}),
}

BOT_IDENTITY_RE = re.compile(
    r"(?:\[bot\]|github[-_ ]?actions|\bbot\b|\bauto(?:mated)?\b|\bci[-_ ]?bot\b|"
    r"\bpipeline\b|\bself\b|\bnone\b|\bunknown\b)",
    re.IGNORECASE,
)

AGENT_IDENTITY_RE = re.compile(
    r"(?:independent[-_ ]?(?:reviewer|auditor)|subagent|\bagent\b|"
    r"antigravity|copilot|codex|\bkilo\b|claude|gemini|\bllm\b)",
    re.IGNORECASE,
)


class EnforcementError(ValueError):
    """Raised when repository state, task audit trail, or commits violate governance rules."""


@dataclass(frozen=True)
class EnforcementSummary:
    """Structured summary of governance enforcement checks."""

    audit_logs: int
    entries: int
    enforced_commits_checked: int
    human_reviewed_tasks: int
    agent_reviewed_tasks: int
    task_state_issues: int


def _find_task_file(task_id: str, repo_root: Path) -> Path | None:
    for folder in ("tasks/active", "tasks/completed"):
        base = repo_root / folder
        if not base.is_dir():
            continue
        matches = sorted(base.glob(f"{task_id}-*.md"))
        if matches:
            return matches[0]
    return None


def _is_bot_identity(identity: str) -> bool:
    cleaned = identity.strip()
    if not cleaned:
        return True
    return bool(BOT_IDENTITY_RE.search(cleaned))


def _classify_reviewer_kind(identity: str) -> str:
    """Distinguish internal/subagent reviewers from human/external reviewers."""

    if _is_bot_identity(identity) or AGENT_IDENTITY_RE.search(identity.strip()):
        return "agent"
    return "human_or_external"


def _required_classes_for_path(path: str) -> frozenset[str] | None:
    if path in ENFORCED_EXACT_PATHS:
        return ENFORCED_EXACT_PATHS[path]
    if path.startswith("backend/requirements"):
        return frozenset({"CONFIG"})
    if path.endswith(".html") and "/" not in path:
        return frozenset({"CODE"})
    for prefix, allowed_classes in ENFORCED_DIR_PREFIXES.items():
        if path.startswith(prefix):
            return allowed_classes
    return None


def _is_enforced_path(path: str) -> bool:
    return _required_classes_for_path(path) is not None


def _read_parsed_task_record(task_file: Path, repo_root: Path) -> ActiveTaskRecord:
    record, issues = parse_active_task_file(task_file, repo_root=repo_root)
    if record is None:
        detail = "; ".join(i.message for i in issues) or "unparseable task file"
        raise EnforcementError(f"invalid task file '{task_file}': {detail}")
    return record


def check_task_state_consistency(repo_root: Path = DEFAULT_REPO_ROOT) -> int:
    """Verify TODO.md, BACKLOG.md, and tasks/active/ parse without cross-source errors."""

    todo_path = repo_root / "tasks" / "TODO.md"
    if not todo_path.is_file():
        return 0
    snapshot = parse_repository_tasks(repo_root)
    if snapshot.errors:
        formatted = "; ".join(f"{err.location}: {err.message}" for err in snapshot.errors)
        raise EnforcementError(f"task state inconsistency detected: {formatted}")
    return len(snapshot.issues)


def check_audit_logs_and_done_tasks(
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    verify_git: bool = False,
    require_human_reviewer: bool = False,
    require_test_evidence: bool = False,
) -> tuple[int, int, int, int]:
    """Verify hash-chained audit logs, approvals, and review gates on DONE tasks.

    Returns ``(log_count, entry_count, human_reviewed_tasks, agent_reviewed_tasks)``.
    """

    try:
        logs = verify_all_audit_files(repo_root=repo_root, verify_git=verify_git)
    except AuditLogError as exc:
        raise EnforcementError(str(exc)) from exc

    human_reviewed_tasks = 0
    agent_reviewed_tasks = 0

    for task_id, entries in sorted(logs.items()):
        task_file = _find_task_file(task_id, repo_root)
        if task_file is None:
            raise EnforcementError(
                f"audit log '{task_id}' has no matching task file in tasks/active or tasks/completed"
            )

        record = _read_parsed_task_record(task_file, repo_root)
        if record.state != "DONE":
            continue

        classes = set(record.classes)
        has_passing_validation = any(
            entry["action"] == "validate" and entry["result"] == "pass"
            for entry in entries
        )
        if not has_passing_validation:
            raise EnforcementError(
                f"DONE task {task_id} audit log lacks a passing 'validate' entry"
            )

        if require_test_evidence:
            has_evidence = any(
                entry["action"] == "validate"
                and entry["result"] == "pass"
                and isinstance(entry.get("validation"), dict)
                and entry["validation"].get("status") == "ok"
                for entry in entries
            )
            if not has_evidence:
                raise EnforcementError(
                    f"DONE task {task_id} lacks a passing 'validate' entry whose validation "
                    "status is 'ok' (--require-test-evidence enabled)"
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

        valid_reviews: list[tuple[dict, str]] = []
        for entry in passing_reviews:
            reviewer_id = (entry.get("reviewer") or entry["actor"]).strip()
            if _is_bot_identity(reviewer_id):
                raise EnforcementError(
                    f"DONE task {task_id} has invalid/bot reviewer identity {reviewer_id!r}"
                )
            if classes.intersection(SEPARATE_REVIEWER_CLASSES) and reviewer_id in implementers:
                continue
            valid_reviews.append((entry, _classify_reviewer_kind(reviewer_id)))

        if classes.intersection(SEPARATE_REVIEWER_CLASSES) and not valid_reviews:
            raise EnforcementError(
                f"DONE task {task_id} ({'+'.join(sorted(classes))}) requires a separate non-bot reviewer distinct from implementer(s)"
            )

        has_human_review = any(kind == "human_or_external" for _, kind in valid_reviews)
        if require_human_reviewer and not has_human_review:
            raise EnforcementError(
                f"DONE task {task_id} lacks a human/external reviewer (--require-human-reviewer enabled)"
            )
        if has_human_review:
            human_reviewed_tasks += 1
        elif valid_reviews:
            agent_reviewed_tasks += 1

        if classes.intersection(HUMAN_APPROVAL_CLASSES):
            if record.approval_status != "APPROVED":
                raise EnforcementError(
                    f"DONE task {task_id} ({'+'.join(sorted(classes))}) requires 'Approval: APPROVED' in {record.path}"
                )
            human_approvals = [
                entry
                for entry in entries
                if entry["action"] == "approve"
                and entry["role"] == "human"
                and entry["result"] == "pass"
            ]
            if not human_approvals:
                raise EnforcementError(
                    f"DONE task {task_id} ({'+'.join(sorted(classes))}) audit log lacks a passing human 'approve' entry"
                )
            valid_human_approval = False
            for entry in human_approvals:
                approval_obj = entry.get("approval")
                approver = (
                    str(approval_obj.get("approver", "")).strip()
                    if isinstance(approval_obj, dict)
                    else ""
                )
                actor = str(entry.get("actor", "")).strip()
                if (
                    approver
                    and not _is_bot_identity(approver)
                    and not AGENT_IDENTITY_RE.search(approver)
                    and not _is_bot_identity(actor)
                    and not AGENT_IDENTITY_RE.search(actor)
                ):
                    valid_human_approval = True
                    break
            if not valid_human_approval:
                raise EnforcementError(
                    f"DONE task {task_id} human 'approve' entry requires a valid non-bot/non-agent approver"
                )

    return (
        len(logs),
        sum(len(v) for v in logs.values()),
        human_reviewed_tasks,
        agent_reviewed_tasks,
    )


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
    strict: bool = False,
) -> int:
    """Verify commits touching enforced paths carry valid Task IDs, scope, class, and approvals."""

    if ".." in commit_spec:
        revs = _git_lines(repo_root, "rev-list", "--no-merges", commit_spec)
    else:
        revs = _git_lines(repo_root, "rev-parse", commit_spec)

    checked = 0
    for rev in revs:
        files = _git_lines(repo_root, "diff-tree", "--no-commit-id", "--name-only", "-r", rev)
        enforced_files = [path for path in files if _is_enforced_path(path)]
        if not enforced_files:
            continue
        checked += 1

        subjects = _git_lines(repo_root, "show", "-s", "--format=%s", rev)
        subject = subjects[0] if subjects else ""
        ids = TASK_ID_FIND_RE.findall(subject)
        if not ids:
            raise EnforcementError(
                f"commit {rev[:8]} ('{subject}') modifies enforced paths {enforced_files} without a Task ID (e.g. T006, IS011, OP001)"
            )

        records: list[ActiveTaskRecord] = []
        for tid in ids:
            task_file = _find_task_file(tid, repo_root)
            if task_file is not None:
                records.append(_read_parsed_task_record(task_file, repo_root))

        if not records:
            raise EnforcementError(
                f"commit {rev[:8]} references unknown Task ID(s) {ids} with no task file in tasks/active or tasks/completed"
            )

        declared_classes = {cls for rec in records for cls in rec.classes}
        claimed_files = {path for rec in records for path in rec.claimed_files}

        if strict and not claimed_files:
            raise EnforcementError(
                f"commit {rev[:8]} references task(s) {ids} without Claimed files under --strict"
            )
        if claimed_files:
            outside = [path for path in files if path not in claimed_files]
            if outside:
                raise EnforcementError(
                    f"commit {rev[:8]} modifies file(s) outside Claimed files of {ids}: {outside}"
                )

        needs_human_approval = False
        for path in enforced_files:
            allowed_classes = _required_classes_for_path(path)
            if allowed_classes is None:
                continue
            if declared_classes and not declared_classes.intersection(allowed_classes):
                raise EnforcementError(
                    f"commit {rev[:8]} modifies '{path}' requiring class {sorted(allowed_classes)}, but task(s) {ids} declare {sorted(declared_classes)}"
                )
            if declared_classes.intersection(allowed_classes).intersection(HUMAN_APPROVAL_CLASSES):
                needs_human_approval = True

        if needs_human_approval and not any(rec.approval_status == "APPROVED" for rec in records):
            raise EnforcementError(
                f"commit {rev[:8]} modifies approval-required path(s) {enforced_files} without 'Approval: APPROVED' on task(s) {ids}"
            )

    return checked


def _parse_timestamp(value: object) -> float | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _normalize_note(note: object) -> str:
    """Normalize a failure note for similarity matching (T017).

    Lowercases, strips digits and punctuation, and collapses whitespace so
    variants such as ``"boom"``, ``"Boom!"`` and ``"boom 1"`` are treated as
    the same failure rather than distinct exact strings.
    """

    if not isinstance(note, str):
        return ""
    lowered = note.lower()
    without_digits = re.sub(r"\d+", "", lowered)
    alnum = re.sub(r"[^a-z0-9]+", " ", without_digits)
    return re.sub(r"\s+", " ", alnum).strip()


def _append_escalation(repo_root: Path, message: str) -> None:
    """Append an escalation to a hash-chained log (T017).

    Writes to ``tasks/audit/escalations.jsonl`` (a separate file from task
    audit logs). Each entry carries ``prev_sha`` and its own ``sha`` so tampering
    with history breaks the chain. This supplements — never replaces — stdout.
    """

    audit_dir = repo_root / "tasks" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    log_path = audit_dir / "escalations.jsonl"

    prev_sha = "GENESIS"
    if log_path.exists():
        try:
            last_line = ""
            for line in log_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    last_line = line
            if last_line:
                prev_sha = json.loads(last_line)["sha"]
        except (OSError, ValueError, KeyError):
            prev_sha = "GENESIS"

    entry = {
        "timestamp": datetime.now().isoformat(),
        "message": message,
        "prev_sha": prev_sha,
    }
    entry["sha"] = hashlib.sha256(
        json.dumps(entry, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def check_repeated_failures(
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    threshold: int = 3,
    window_seconds: int = 3600,
) -> tuple[str, ...]:
    """Escalate tasks with repeated identical failures (T014).

    A task that records ``threshold`` failures with the same action and a
    *similar* note (normalized: lowercase, digits and punctuation stripped) within
    ``window_seconds`` is surfaced as an escalation message. Similarity matching
    (not exact) ensures minor text variations do not evade detection. This is a
    WARNING that goes to the log only — it never raises and never hard-stops the
    pipeline. A hard stop is a human decision.
    """

    audit_dir = repo_root / "tasks" / "audit"
    if not audit_dir.is_dir():
        return ()

    escalations: list[str] = []
    for path in sorted(audit_dir.glob("*.jsonl")):
        if path.name == "escalations.jsonl":
            continue
        try:
            raw_lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue

        failures: list[dict] = []
        for line in raw_lines:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and obj.get("result") == "fail":
                failures.append(obj)

        failures.sort(key=lambda entry: str(entry.get("timestamp", "")))

        run_key: tuple[object, object] | None = None
        run_start: float | None = None
        run_count = 0
        for entry in failures:
            key = (entry.get("action"), _normalize_note(entry.get("note")))
            ts = _parse_timestamp(entry.get("timestamp"))
            within_window = (
                ts is not None
                and run_start is not None
                and 0 <= (ts - run_start) <= window_seconds
            )
            if key == run_key and within_window:
                run_count += 1
            else:
                run_key = key
                run_start = ts
                run_count = 1
            if run_count >= threshold:
                escalations.append(
                    f"{path.stem}: {run_count} identical '{key[0]}' failures within "
                    f"{window_seconds}s — escalate to human review (not a hard stop)"
                )
                break

    return tuple(escalations)


def run_enforcement(
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    verify_git: bool = False,
    check_head: bool = False,
    git_range: str | None = None,
    strict: bool = False,
    require_human_reviewer: bool = False,
    require_test_evidence: bool = False,
    block_on_identity_debt: bool = False,
) -> EnforcementSummary:
    """Run all governance enforcement checks and return summary metrics."""

    task_state_issues = check_task_state_consistency(repo_root=repo_root)
    log_count, entry_count, human_reviewed, agent_reviewed = check_audit_logs_and_done_tasks(
        repo_root=repo_root,
        verify_git=verify_git or check_head or bool(git_range),
        require_human_reviewer=require_human_reviewer,
        require_test_evidence=require_test_evidence,
    )
    if block_on_identity_debt:
        debt_state = verify_identity_debt(repo_root=repo_root)
        if not debt_state["chain_ok"]:
            raise EnforcementError("identity-debt chain is broken (tampered or inconsistent)")
        if debt_state["overdue"]:
            ids = ", ".join(sorted(str(d.get("id")) for d in debt_state["overdue"]))
            raise EnforcementError(
                f"open identity-debt past deadline blocks this gate: {ids}"
            )
    commits_checked = 0
    if git_range:
        commits_checked = check_commit_traceability(
            git_range,
            repo_root=repo_root,
            strict=strict,
        )
    elif check_head:
        commits_checked = check_commit_traceability(
            "HEAD",
            repo_root=repo_root,
            strict=strict,
        )
    return EnforcementSummary(
        audit_logs=log_count,
        entries=entry_count,
        enforced_commits_checked=commits_checked,
        human_reviewed_tasks=human_reviewed,
        agent_reviewed_tasks=agent_reviewed,
        task_state_issues=task_state_issues,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enforce autonomous task governance and audit trails.")
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--verify-git", action="store_true")
    parser.add_argument("--check-head", action="store_true")
    parser.add_argument("--git-range", default=None)
    parser.add_argument("--strict", action="store_true", help="Strict fail-closed verification including Claimed files.")
    parser.add_argument(
        "--require-human-reviewer",
        action="store_true",
        help="Reject DONE tasks whose audit review only reflects an internal agent/subagent reviewer.",
    )
    parser.add_argument(
        "--require-test-evidence",
        action="store_true",
        help="Reject DONE tasks whose passing 'validate' entry carries no test evidence.",
    )
    parser.add_argument(
        "--check-failures",
        action="store_true",
        help="Escalate (log only, never hard-stop) tasks with repeated identical failures.",
    )
    parser.add_argument(
        "--block-on-identity-debt",
        action="store_true",
        help="Secondary gate: fail if any identity-debt is open past its deadline "
        "(main --strict gate stays green).",
    )
    parser.add_argument(
        "--failure-threshold",
        type=int,
        default=3,
        help="Number of identical failures that triggers an escalation (default 3).",
    )
    parser.add_argument(
        "--failure-window-seconds",
        type=int,
        default=3600,
        help="Time window in seconds for repeated-failure detection (default 3600).",
    )
    args = parser.parse_args(argv)

    try:
        summary = run_enforcement(
            repo_root=args.repo_root,
            verify_git=args.verify_git,
            check_head=args.check_head,
            git_range=args.git_range,
            strict=args.strict,
            require_human_reviewer=args.require_human_reviewer,
            require_test_evidence=args.require_test_evidence,
            block_on_identity_debt=args.block_on_identity_debt,
        )
        print(
            "Task enforcement passed: "
            f"audit_logs={summary.audit_logs} "
            f"entries={summary.entries} "
            f"enforced_commits_checked={summary.enforced_commits_checked} "
            f"human_reviewed_tasks={summary.human_reviewed_tasks} "
            f"agent_reviewed_tasks={summary.agent_reviewed_tasks} "
            f"task_state_issues={summary.task_state_issues}"
        )
        if args.check_failures:
            for line in check_repeated_failures(
                repo_root=args.repo_root,
                threshold=args.failure_threshold,
                window_seconds=args.failure_window_seconds,
            ):
                print(f"ESCALATION: {line}")
                _append_escalation(args.repo_root, line)
        return 0
    except EnforcementError as exc:
        print(f"Task enforcement failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
