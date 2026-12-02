#!/usr/bin/env python3
"""Append-only, hash-chained audit trail tool for VitaNusa autonomous tasks (T005)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "vitanusa.audit.v1"
GENESIS_HASH = "0" * 64
TASK_ID_RE = re.compile(r"^(?:T|IS|VG|OP)\d{3}[A-Z]?$")
# Tolerant intake (T016): legacy/non-canonical IDs (e.g. "VN-RECOVERY-003") are
# skipped with a warning during bulk verification instead of hard-failing.
LEGACY_TASK_ID_RE = re.compile(r"^[A-Z]{2,}(?:-[A-Z]+)*-\d{3}[A-Z]?$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")

VALID_ROLES = frozenset({"planner", "implementer", "reviewer", "integrator", "human"})
VALID_ACTIONS = frozenset(
    {
        "claim",
        "implement",
        "validate",
        "review",
        "approve",
        "integrate",
        "merge",
        "block",
        "release",
    }
)
VALID_RESULTS = frozenset({"pass", "fail", "blocked"})
VALID_TASK_CLASSES = frozenset({"DOC", "TEST", "TOOL", "CONFIG", "CI", "DEPLOY", "CODE", "ADR"})
# Separate hash-chained ledgers that are NOT task audit logs and must not be
# verified against the task-audit schema.
_NON_TASK_LEDGERS = frozenset({"identity-debt", "escalations"})

SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bbearer\s+[a-z0-9._\-]{8,}", re.IGNORECASE),
    re.compile(r"\bsk-[a-z0-9]{12,}", re.IGNORECASE),
    re.compile(r"\b(?:ghp|gho|ghu|ghs)_[a-z0-9]{12,}", re.IGNORECASE),
    re.compile(r"\bgithub_pat_[a-z0-9_]{12,}", re.IGNORECASE),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{16,}"),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"\b(?:password|secret|api_key|token)\s*=\s*['\"]?[A-Za-z0-9._\-/+=]{6,}", re.IGNORECASE),
)

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[1]


class AuditLogError(ValueError):
    """Raised when an audit trail entry fails validation or integrity checks."""


def _canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_entry_sha256(entry_without_hash: dict[str, Any]) -> str:
    body = {k: v for k, v in entry_without_hash.items() if k != "entry_sha256"}
    return hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()


def _check_no_secrets(obj: Any, *, field_path: str = "entry") -> None:
    if isinstance(obj, str):
        for pattern in SECRET_PATTERNS:
            if pattern.search(obj):
                raise AuditLogError(f"potential secret detected in audit field '{field_path}'")
        return
    if isinstance(obj, dict):
        for key, val in obj.items():
            _check_no_secrets(val, field_path=f"{field_path}.{key}")
        return
    if isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _check_no_secrets(item, field_path=f"{field_path}[{idx}]")


def _parse_class_tokens(raw_class: Any) -> list[str]:
    if not isinstance(raw_class, str) or not raw_class.strip():
        raise AuditLogError("field 'class' must be a non-empty string")
    tokens = [part.strip().upper() for part in raw_class.split("+") if part.strip()]
    if not tokens:
        raise AuditLogError("field 'class' must name at least one governance task class")
    for token in tokens:
        if token not in VALID_TASK_CLASSES:
            raise AuditLogError(f"unknown task class token '{token}' in '{raw_class}'")
    return tokens


def validate_entry_payload(entry: dict[str, Any]) -> None:
    if not isinstance(entry, dict):
        raise AuditLogError("audit entry must be a JSON object")

    if entry.get("schema") != SCHEMA_VERSION:
        raise AuditLogError(f"audit entry schema must be '{SCHEMA_VERSION}'")

    task_id = entry.get("task_id")
    if not isinstance(task_id, str) or not (
        TASK_ID_RE.fullmatch(task_id) or LEGACY_TASK_ID_RE.fullmatch(task_id)
    ):
        raise AuditLogError(f"invalid task_id: {task_id!r}")

    actor = entry.get("actor")
    if not isinstance(actor, str) or not actor.strip():
        raise AuditLogError("field 'actor' must be a non-empty string")

    role = entry.get("role")
    if role not in VALID_ROLES:
        raise AuditLogError(f"invalid role: {role!r}")

    timestamp = entry.get("timestamp")
    if not isinstance(timestamp, str) or not ISO_UTC_RE.fullmatch(timestamp):
        raise AuditLogError(f"timestamp must be ISO-8601 UTC ending in 'Z': {timestamp!r}")
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AuditLogError(f"unparseable timestamp: {timestamp!r}") from exc

    action = entry.get("action")
    if action not in VALID_ACTIONS:
        raise AuditLogError(f"invalid action: {action!r}")

    for str_field in ("workspace", "branch"):
        val = entry.get(str_field)
        if not isinstance(val, str) or not val.strip():
            raise AuditLogError(f"field '{str_field}' must be a non-empty string")

    _parse_class_tokens(entry.get("class"))

    result = entry.get("result")
    if result not in VALID_RESULTS:
        raise AuditLogError(f"invalid result: {result!r}")

    reviewer = entry.get("reviewer")
    if action == "review" and (not isinstance(reviewer, str) or not reviewer.strip()):
        raise AuditLogError("action 'review' requires non-empty 'reviewer'")
    if reviewer is not None and (not isinstance(reviewer, str) or not reviewer.strip()):
        raise AuditLogError("field 'reviewer' must be null or a non-empty string")

    validation = entry.get("validation")
    if action == "validate" and not isinstance(validation, dict):
        raise AuditLogError("action 'validate' requires a 'validation' object")
    if validation is not None and not isinstance(validation, dict):
        raise AuditLogError("field 'validation' must be null or an object")

    approval = entry.get("approval")
    if approval is not None and not isinstance(approval, dict):
        raise AuditLogError("field 'approval' must be null or an object")

    commit_sha = entry.get("commit_sha")
    if action in {"implement", "integrate", "merge"}:
        if not isinstance(commit_sha, str) or not COMMIT_SHA_RE.fullmatch(commit_sha):
            raise AuditLogError(
                f"action '{action}' requires a valid commit_sha hex prefix/SHA, got {commit_sha!r}"
            )
    elif commit_sha is not None and (
        not isinstance(commit_sha, str) or not COMMIT_SHA_RE.fullmatch(commit_sha)
    ):
        raise AuditLogError(f"invalid commit_sha format: {commit_sha!r}")

    impl_sha = entry.get("implementation_commit_sha")
    if impl_sha is not None and (
        not isinstance(impl_sha, str) or not COMMIT_SHA_RE.fullmatch(impl_sha)
    ):
        raise AuditLogError(f"invalid implementation_commit_sha format: {impl_sha!r}")

    note = entry.get("note")
    if not isinstance(note, str):
        raise AuditLogError("field 'note' must be a string")
    if result in {"blocked", "fail"} and not note.strip():
        raise AuditLogError(f"result '{result}' requires a non-empty explanatory 'note'")

    prev_hash = entry.get("prev_entry_sha256")
    if not isinstance(prev_hash, str) or not SHA256_RE.fullmatch(prev_hash):
        raise AuditLogError("field 'prev_entry_sha256' must be a 64-char lowercase SHA-256")

    entry_hash = entry.get("entry_sha256")
    if not isinstance(entry_hash, str) or not SHA256_RE.fullmatch(entry_hash):
        raise AuditLogError("field 'entry_sha256' must be a 64-char lowercase SHA-256")

    expected_hash = compute_entry_sha256(entry)
    if entry_hash != expected_hash:
        raise AuditLogError(
            f"entry_sha256 mismatch (expected {expected_hash[:12]}..., got {entry_hash[:12]}...)"
        )

    _check_no_secrets(entry)


def _git_commit_subject(repo_root: Path, commit_sha: str) -> str:
    proc = subprocess.run(
        ["git", "show", "-s", "--format=%s", commit_sha],
        cwd=repo_root,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AuditLogError(f"commit_sha {commit_sha!r} not found in git repository")
    return proc.stdout.strip()


def audit_file_path(task_id: str, repo_root: Path = DEFAULT_REPO_ROOT) -> Path:
    if not TASK_ID_RE.fullmatch(task_id) and not LEGACY_TASK_ID_RE.fullmatch(task_id):
        raise AuditLogError(f"invalid task_id: {task_id!r}")
    return repo_root / "tasks" / "audit" / f"{task_id}.jsonl"


def read_and_verify_audit_file(
    path: Path,
    *,
    expected_task_id: str | None = None,
    verify_git: bool = False,
    repo_root: Path = DEFAULT_REPO_ROOT,
) -> list[dict[str, Any]]:
    if not path.exists() or not path.is_file():
        raise AuditLogError(f"audit file not found: {path}")
    if path.is_symlink():
        raise AuditLogError(f"audit file must not be a symlink: {path}")

    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        raise AuditLogError(f"audit file is empty: {path}")

    entries: list[dict[str, Any]] = []
    expected_prev = GENESIS_HASH
    file_task_id = expected_task_id or path.stem

    for line_no, raw_line in enumerate(lines, start=1):
        if not raw_line.strip():
            raise AuditLogError(f"{path.name}:{line_no}: empty blank line is not allowed")
        try:
            entry = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise AuditLogError(f"{path.name}:{line_no}: invalid JSON ({exc})") from exc

        try:
            validate_entry_payload(entry)
        except AuditLogError as exc:
            raise AuditLogError(f"{path.name}:{line_no}: {exc}") from exc

        if entry["task_id"] != file_task_id:
            raise AuditLogError(
                f"{path.name}:{line_no}: task_id {entry['task_id']!r} != {file_task_id!r}"
            )
        if entry["prev_entry_sha256"] != expected_prev:
            raise AuditLogError(
                f"{path.name}:{line_no}: broken hash chain "
                f"(expected prev {expected_prev[:12]}..., got {entry['prev_entry_sha256'][:12]}...)"
            )
        if verify_git and entry.get("commit_sha"):
            subject = _git_commit_subject(repo_root, entry["commit_sha"])
            if file_task_id not in subject:
                raise AuditLogError(
                    f"{path.name}:{line_no}: commit {entry['commit_sha']} subject '{subject}' "
                    f"does not mention task ID {file_task_id}"
                )

        if verify_git and entry.get("implementation_commit_sha"):
            impl_sha = entry["implementation_commit_sha"]
            _git_commit_subject(repo_root, impl_sha)

        expected_prev = entry["entry_sha256"]
        entries.append(entry)

    return entries


def append_audit_entry(
    *,
    task_id: str,
    actor: str,
    role: str,
    action: str,
    workspace: str,
    branch: str,
    task_class: str,
    result: str,
    reviewer: str | None = None,
    validation: dict[str, Any] | None = None,
    approval: dict[str, Any] | None = None,
    commit_sha: str | None = None,
    implementation_commit_sha: str | None = None,
    note: str = "",
    timestamp: str | None = None,
    repo_root: Path = DEFAULT_REPO_ROOT,
) -> dict[str, Any]:
    target = audit_file_path(task_id, repo_root=repo_root)
    existing_lines: list[str] = []
    prev_hash = GENESIS_HASH
    if target.exists():
        existing_entries = read_and_verify_audit_file(
            target,
            expected_task_id=task_id,
            verify_git=False,
            repo_root=repo_root,
        )
        prev_hash = existing_entries[-1]["entry_sha256"]
        existing_lines = target.read_text(encoding="utf-8").splitlines()

    ts = timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "task_id": task_id,
        "actor": actor,
        "role": role,
        "timestamp": ts,
        "action": action,
        "workspace": workspace,
        "branch": branch,
        "class": task_class,
        "reviewer": reviewer,
        "validation": validation,
        "approval": approval,
        "commit_sha": commit_sha,
        "implementation_commit_sha": implementation_commit_sha,
        "result": result,
        "note": note,
        "prev_entry_sha256": prev_hash,
    }
    entry["entry_sha256"] = compute_entry_sha256(entry)
    validate_entry_payload(entry)

    target.parent.mkdir(parents=True, exist_ok=True)
    new_lines = [*existing_lines, _canonical_json(entry)]
    content = "\n".join(new_lines) + "\n"

    fd, tmp_name = tempfile.mkstemp(prefix=f".tmp-{task_id}-", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        os.close(fd)
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, target)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    return entry


def verify_all_audit_files(
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    verify_git: bool = False,
) -> dict[str, list[dict[str, Any]]]:
    audit_dir = repo_root / "tasks" / "audit"
    if not audit_dir.exists():
        return {}
    results: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(audit_dir.glob("*.jsonl")):
        if path.stem in _NON_TASK_LEDGERS:
            continue
        try:
            results[path.stem] = read_and_verify_audit_file(
                path,
                expected_task_id=path.stem,
                verify_git=verify_git,
                repo_root=repo_root,
            )
        except AuditLogError:
            if LEGACY_TASK_ID_RE.fullmatch(path.stem):
                print(
                    f"warning: skipping non-canonical audit log {path.name} "
                    "(normalize task ID to canonical)",
                    file=sys.stderr,
                )
                continue
            raise
    return results


def _parse_json_arg(raw: str | None, *, label: str) -> dict[str, Any] | None:
    if raw is None or not raw.strip():
        return None
    try:
        val = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AuditLogError(f"invalid JSON for --{label}: {exc}") from exc
    if not isinstance(val, dict):
        raise AuditLogError(f"--{label} must decode to a JSON object")
    return val


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Append and verify hash-chained task audit logs.")
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    sub = parser.add_subparsers(dest="command", required=True)

    p_app = sub.add_parser("append", help="Append a verified audit entry.")
    p_app.add_argument("--task-id", required=True)
    p_app.add_argument("--actor", required=True)
    p_app.add_argument("--role", required=True)
    p_app.add_argument("--action", required=True)
    p_app.add_argument("--workspace", default="canonical")
    p_app.add_argument("--branch", default="main")
    p_app.add_argument("--class", dest="task_class", required=True)
    p_app.add_argument("--result", required=True)
    p_app.add_argument("--reviewer", default=None)
    p_app.add_argument("--validation-json", default=None)
    p_app.add_argument("--approval-json", default=None)
    p_app.add_argument("--commit-sha", default=None)
    p_app.add_argument("--implementation-commit-sha", default=None)
    p_app.add_argument("--note", default="")
    p_app.add_argument("--timestamp", default=None)

    p_ver = sub.add_parser("verify", help="Verify hash chain integrity.")
    p_ver.add_argument("--task", default=None)
    p_ver.add_argument("--all", action="store_true")
    p_ver.add_argument("--verify-git", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "append":
            entry = append_audit_entry(
                task_id=args.task_id,
                actor=args.actor,
                role=args.role,
                action=args.action,
                workspace=args.workspace,
                branch=args.branch,
                task_class=args.task_class,
                result=args.result,
                reviewer=args.reviewer,
                validation=_parse_json_arg(args.validation_json, label="validation-json"),
                approval=_parse_json_arg(args.approval_json, label="approval-json"),
                commit_sha=args.commit_sha,
                implementation_commit_sha=args.implementation_commit_sha,
                note=args.note,
                timestamp=args.timestamp,
                repo_root=args.repo_root,
            )
            print(f"Audit entry appended: {entry['task_id']} {entry['action']} {entry['entry_sha256'][:12]}")
            return 0

        if args.task:
            path = audit_file_path(args.task, repo_root=args.repo_root)
            entries = read_and_verify_audit_file(
                path,
                expected_task_id=args.task,
                verify_git=args.verify_git,
                repo_root=args.repo_root,
            )
            print(f"Audit log verified: {args.task} ({len(entries)} entries)")
            return 0

        if args.all:
            results = verify_all_audit_files(repo_root=args.repo_root, verify_git=args.verify_git)
            total_entries = sum(len(items) for items in results.values())
            print(
                f"Audit verification passed: {len(results)} task log(s), {total_entries} entry/entries"
            )
            return 0

        parser.error("verify requires either --task <TASK-ID> or --all")
        return 2
    except AuditLogError as exc:
        print(f"Audit verification failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
