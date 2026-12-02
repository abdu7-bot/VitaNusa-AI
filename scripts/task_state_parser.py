#!/usr/bin/env python3
"""Read-only task-state parser for TODO.md, tasks/active/, and BACKLOG.md (T010)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[1]

CANONICAL_STATES: frozenset[str] = frozenset(
    {
        "BACKLOG",
        "READY",
        "ACTIVE",
        "TESTING",
        "REVIEW",
        "DONE",
        "BLOCKED",
        "FAILED",
    }
)

VALID_TASK_CLASSES: frozenset[str] = frozenset(
    {"DOC", "TEST", "TOOL", "CONFIG", "CI", "DEPLOY", "CODE", "ADR"}
)

TASK_ID_RE = re.compile(r"\b((?:T|IS|VG|OP)\d{3}[A-Z]?)\b")
HEADING_TASK_RE = re.compile(
    r"^#\s+(?P<task_id>(?:T|IS|VG|OP)\d{3}[A-Z]?)\s*(?:[—–-]+|:)?\s*(?P<title>.*)$"
)
# Tolerant intake (T016): accept legacy/non-canonical IDs like "VN-RECOVERY-003"
# at intake, then surface a warning instead of a hard error.
LEGACY_TASK_ID_RE = re.compile(r"^[A-Z]{2,}(?:-[A-Z]+)*-\d{3}[A-Z]?$")
LEGACY_TASK_ID_SEARCH_RE = re.compile(r"[A-Z]{2,}(?:-[A-Z]+)*-\d{3}[A-Z]?")
LEGACY_HEADING_RE = re.compile(
    r"^#\s+(?P<task_id>[A-Z]{2,}(?:-[A-Z]+)*-\d{3}[A-Z]?)\s*(?:[—–-]+|:)?\s*(?P<title>.*)$"
)
SECTION_RE = re.compile(r"^(#{2,3})\s+(?P<title>.+?)\s*$")
CHECKBOX_LINE_RE = re.compile(r"^-\s*\[(?P<mark>[ xX])\]\s+(?P<body>.+?)\s*$")
MALFORMED_CHECKBOX_RE = re.compile(r"^-\s*\[[^\]]*\]")
METADATA_LINE_RE = re.compile(r"^\*\*(?P<key>[A-Za-z][A-Za-z0-9 _/-]*):\*\*\s*(?P<value>.*)$")
ACTIVE_FILE_REF_RE = re.compile(r"`?(tasks/active/[A-Za-z0-9._-]+\.md)`?")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
STATE_PREFIX_RE = re.compile(
    r"^(BACKLOG|READY|ACTIVE|TESTING|REVIEW|DONE|BLOCKED|FAILED)\b",
    re.IGNORECASE,
)


class TaskParserError(ValueError):
    """Raised when strict task-state parsing finds structural or state violations."""


@dataclass(frozen=True)
class ParseIssue:
    """Structured warning or error emitted while parsing task queues or task records."""

    severity: str  # "error" | "warning"
    location: str
    code: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class QueueTaskItem:
    """One checkbox entry parsed from tasks/TODO.md or tasks/BACKLOG.md."""

    source: str
    line: int
    section: str
    task_id: str | None
    title: str
    checked: bool
    inferred_state: str
    active_file: str | None
    raw_body: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ActiveTaskRecord:
    """Structured metadata parsed from one file in tasks/active/*.md."""

    task_id: str
    title: str
    path: str
    state: str
    raw_state: str
    priority: str | None
    classes: tuple[str, ...]
    dependencies: tuple[str, ...]
    owner: str | None
    reviewer: str | None
    claimed_at: str | None
    claimed_files: tuple[str, ...]
    approval_status: str
    raw_approval: str | None
    commit: str | None
    branch: str | None
    workspace: str | None
    acceptance_total: int
    acceptance_checked: int
    acceptance_unchecked: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class UnifiedTaskState:
    """Merged view of a task across TODO.md and tasks/active/."""

    task_id: str
    effective_state: str
    title: str
    todo_item: QueueTaskItem | None
    active_record: ActiveTaskRecord | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "effective_state": self.effective_state,
            "title": self.title,
            "todo_item": self.todo_item.to_dict() if self.todo_item else None,
            "active_record": self.active_record.to_dict() if self.active_record else None,
        }


@dataclass(frozen=True)
class TaskRepositorySnapshot:
    """Complete parsed state of TODO.md, BACKLOG.md, and tasks/active/."""

    repo_root: str
    todo_items: tuple[QueueTaskItem, ...]
    backlog_items: tuple[QueueTaskItem, ...]
    active_tasks: tuple[ActiveTaskRecord, ...]
    tasks_by_id: dict[str, UnifiedTaskState] = field(default_factory=dict)
    issues: tuple[ParseIssue, ...] = ()

    @property
    def errors(self) -> tuple[ParseIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "error")

    @property
    def warnings(self) -> tuple[ParseIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "warning")

    def summary_counts(self) -> dict[str, Any]:
        state_counts: dict[str, int] = {}
        for entry in self.tasks_by_id.values():
            state_counts[entry.effective_state] = state_counts.get(entry.effective_state, 0) + 1
        return {
            "todo_total": len(self.todo_items),
            "todo_checked": sum(1 for item in self.todo_items if item.checked),
            "backlog_total": len(self.backlog_items),
            "backlog_checked": sum(1 for item in self.backlog_items if item.checked),
            "active_records_total": len(self.active_tasks),
            "merged_tasks_total": len(self.tasks_by_id),
            "states": dict(sorted(state_counts.items())),
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_root": self.repo_root,
            "summary": self.summary_counts(),
            "todo_items": [item.to_dict() for item in self.todo_items],
            "backlog_items": [item.to_dict() for item in self.backlog_items],
            "active_tasks": [rec.to_dict() for rec in self.active_tasks],
            "tasks_by_id": {tid: entry.to_dict() for tid, entry in sorted(self.tasks_by_id.items())},
            "issues": [issue.to_dict() for issue in self.issues],
        }


def _strip_backticks(value: str) -> str:
    return value.strip().strip("`").strip()


def normalize_task_state(raw_state: str | None) -> str:
    """Normalize a state/status string to a canonical workflow state or 'UNKNOWN'."""

    if not raw_state:
        return "UNKNOWN"
    cleaned = _strip_backticks(raw_state)
    match = STATE_PREFIX_RE.match(cleaned)
    if match:
        return match.group(1).upper()
    return "UNKNOWN"


def _infer_queue_item_state(body: str, checked: bool, *, default_unchecked: str) -> str:
    if checked:
        return "DONE"
    lowered = body.lower()
    if "task ready" in lowered or "ready" in lowered and "awaiting human approval" in lowered:
        return "READY"
    if "blocked" in lowered:
        return "BLOCKED"
    if "failed" in lowered:
        return "FAILED"
    return default_unchecked


def _extract_leading_task_id(body: str) -> tuple[str | None, str]:
    cleaned = body.strip()
    match = re.match(r"^`?(?P<task_id>(?:T|IS|VG|OP)\d{3}[A-Z]?)`?\s+(?P<rest>.*)$", cleaned)
    if match:
        return match.group("task_id"), match.group("rest").strip()
    return None, cleaned


def _parse_queue_markdown(
    file_path: Path,
    relative_source: str,
    *,
    default_unchecked: str,
    require_task_id_prefix: bool,
) -> tuple[list[QueueTaskItem], list[ParseIssue]]:
    issues: list[ParseIssue] = []
    items: list[QueueTaskItem] = []

    if not file_path.is_file():
        issues.append(
            ParseIssue("error", relative_source, "missing-file", f"required file not found: {relative_source}")
        )
        return items, issues

    try:
        lines = file_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        issues.append(
            ParseIssue("error", relative_source, "read-error", f"cannot read {relative_source}: {exc}")
        )
        return items, issues

    in_fence = False
    current_section = ""

    for line_no, line in enumerate(lines, start=1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        sec_match = SECTION_RE.match(line)
        if sec_match:
            current_section = sec_match.group("title").strip()
            continue

        stripped = line.lstrip()
        if not stripped.startswith("-"):
            continue

        cb_match = CHECKBOX_LINE_RE.match(stripped)
        if cb_match is None:
            if MALFORMED_CHECKBOX_RE.match(stripped):
                issues.append(
                    ParseIssue(
                        "error",
                        f"{relative_source}:{line_no}",
                        "malformed-checkbox",
                        "checkbox must use '- [ ]', '- [x]', or '- [X]'",
                    )
                )
            continue

        checked = cb_match.group("mark").lower() == "x"
        body = cb_match.group("body").strip()
        task_id, remainder = _extract_leading_task_id(body)

        if require_task_id_prefix and task_id is None and re.match(r"^[A-Z]+\d", body):
            issues.append(
                ParseIssue(
                    "error",
                    f"{relative_source}:{line_no}",
                    "malformed-task-id",
                    f"task id does not match canonical pattern: {body!r}",
                )
            )

        ref_match = ACTIVE_FILE_REF_RE.search(body)
        active_file = ref_match.group(1) if ref_match else None

        inferred_state = _infer_queue_item_state(
            body,
            checked,
            default_unchecked=default_unchecked,
        )
        title = remainder if task_id else body
        items.append(
            QueueTaskItem(
                source=relative_source,
                line=line_no,
                section=current_section,
                task_id=task_id,
                title=title,
                checked=checked,
                inferred_state=inferred_state,
                active_file=active_file,
                raw_body=body,
            )
        )

    return items, issues


def parse_todo_file(repo_root: Path = DEFAULT_REPO_ROOT) -> tuple[list[QueueTaskItem], list[ParseIssue]]:
    """Parse tasks/TODO.md checkbox entries and sections."""

    return _parse_queue_markdown(
        repo_root / "tasks" / "TODO.md",
        "tasks/TODO.md",
        default_unchecked="READY",
        require_task_id_prefix=True,
    )


def parse_backlog_file(repo_root: Path = DEFAULT_REPO_ROOT) -> tuple[list[QueueTaskItem], list[ParseIssue]]:
    """Parse tasks/BACKLOG.md checkbox entries and phases."""

    return _parse_queue_markdown(
        repo_root / "tasks" / "BACKLOG.md",
        "tasks/BACKLOG.md",
        default_unchecked="BACKLOG",
        require_task_id_prefix=False,
    )


def _parse_classes(raw_class: str | None) -> tuple[str, ...]:
    if not raw_class:
        return ()
    # Handle descriptions like "DOC now; future implementation task must be CODE + TEST"
    head = raw_class.split(";", 1)[0]
    found: list[str] = []
    for token in re.findall(r"\b([A-Z]{2,6})\b", head.upper()):
        if token in VALID_TASK_CLASSES and token not in found:
            found.append(token)
    return tuple(found)


def _parse_dependencies(raw_dep: str | None) -> tuple[str, ...]:
    if not raw_dep:
        return ()
    lowered = raw_dep.strip().lower()
    if lowered in {"none", "tidak ada", "-", "—"}:
        return ()
    found: list[str] = []
    for tid in TASK_ID_RE.findall(raw_dep):
        if tid not in found:
            found.append(tid)
    return tuple(found)


def _parse_claimed_files(raw_files: str | None) -> tuple[str, ...]:
    if not raw_files:
        return ()
    backticked = [item.strip() for item in re.findall(r"`([^`]+)`", raw_files) if item.strip()]
    if backticked:
        return tuple(backticked)
    return tuple(part.strip() for part in raw_files.split(",") if part.strip())


def _normalize_approval(raw_approval: str | None) -> str:
    if not raw_approval:
        return "UNSPECIFIED"
    lowered = raw_approval.strip().lower()
    if lowered.startswith("approved"):
        return "APPROVED"
    if lowered.startswith("pending"):
        return "PENDING"
    if "not required" in lowered:
        return "NOT_REQUIRED"
    if "approved" in lowered:
        return "APPROVED"
    return "UNSPECIFIED"


def parse_active_task_file(
    task_path: Path,
    repo_root: Path = DEFAULT_REPO_ROOT,
) -> tuple[ActiveTaskRecord | None, list[ParseIssue]]:
    """Parse a single task markdown file under tasks/active/."""

    try:
        rel_path = task_path.relative_to(repo_root).as_posix()
    except ValueError:
        rel_path = task_path.as_posix()

    issues: list[ParseIssue] = []
    try:
        lines = task_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        issues.append(ParseIssue("error", rel_path, "read-error", f"cannot read task file: {exc}"))
        return None, issues

    task_id: str | None = None
    title = ""
    metadata: dict[str, str] = {}
    approval_record_value: str | None = None

    in_fence = False
    in_acceptance = False
    in_approval_record = False
    acceptance_total = 0
    acceptance_checked = 0

    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        if task_id is None and line.startswith("# "):
            heading_match = HEADING_TASK_RE.match(line)
            if heading_match:
                task_id = heading_match.group("task_id").strip()
                title = heading_match.group("title").strip()
                continue
            legacy_heading = LEGACY_HEADING_RE.match(line)
            if legacy_heading:
                task_id = legacy_heading.group("task_id").strip()
                title = legacy_heading.group("title").strip()
                issues.append(
                    ParseIssue(
                        "warning",
                        rel_path,
                        "non-canonical-task-id",
                        f"task ID {task_id!r} is non-canonical; accepted at intake (normalize to canonical)",
                    )
                )
                continue

        sec_match = SECTION_RE.match(line)
        if sec_match:
            section_name = sec_match.group("title").strip().lower()
            in_acceptance = "acceptance criteria" in section_name
            in_approval_record = "human approval record" in section_name
            continue

        if in_acceptance:
            cb_match = CHECKBOX_LINE_RE.match(line.lstrip())
            if cb_match:
                acceptance_total += 1
                if cb_match.group("mark").lower() == "x":
                    acceptance_checked += 1
                continue

        meta_match = METADATA_LINE_RE.match(line.strip())
        if meta_match:
            key = meta_match.group("key").strip().lower()
            value = meta_match.group("value").strip()
            if in_approval_record and key == "approval":
                approval_record_value = value
            elif key not in metadata:
                metadata[key] = value

    if task_id is None:
        stem_match = TASK_ID_RE.search(task_path.stem)
        if stem_match:
            task_id = stem_match.group(1)
            issues.append(
                ParseIssue(
                    "warning",
                    rel_path,
                    "missing-heading-task-id",
                    "H1 heading missing canonical task ID; fell back to filename",
                )
            )
        else:
            legacy_stem = LEGACY_TASK_ID_SEARCH_RE.search(task_path.stem)
            if legacy_stem:
                task_id = legacy_stem.group(0)
                issues.append(
                    ParseIssue(
                        "warning",
                        rel_path,
                        "non-canonical-task-id",
                        f"task ID {task_id!r} is non-canonical; accepted at intake (normalize to canonical)",
                    )
                )
            else:
                issues.append(
                    ParseIssue(
                        "error",
                        rel_path,
                        "missing-task-id",
                        "task file lacks canonical Task ID in heading or filename",
                    )
                )
                return None, issues

    raw_state = metadata.get("state") or metadata.get("status") or ""
    normalized_state = normalize_task_state(raw_state)
    if normalized_state == "UNKNOWN":
        issues.append(
            ParseIssue(
                "error",
                rel_path,
                "invalid-state",
                f"unrecognized or missing State/Status value: {raw_state!r}",
            )
        )

    raw_approval = metadata.get("approval") or approval_record_value
    approval_status = _normalize_approval(raw_approval)

    record = ActiveTaskRecord(
        task_id=task_id,
        title=title or task_path.stem,
        path=rel_path,
        state=normalized_state,
        raw_state=raw_state,
        priority=_strip_backticks(metadata["priority"]) if "priority" in metadata else None,
        classes=_parse_classes(metadata.get("class")),
        dependencies=_parse_dependencies(metadata.get("dependency") or metadata.get("dependencies")),
        owner=metadata.get("owner"),
        reviewer=metadata.get("reviewer"),
        claimed_at=_strip_backticks(metadata["claimed at"]) if "claimed at" in metadata else None,
        claimed_files=_parse_claimed_files(metadata.get("claimed files")),
        approval_status=approval_status,
        raw_approval=raw_approval,
        commit=metadata.get("commit"),
        branch=_strip_backticks(metadata["branch"]) if "branch" in metadata else None,
        workspace=_strip_backticks(metadata["workspace"]) if "workspace" in metadata else None,
        acceptance_total=acceptance_total,
        acceptance_checked=acceptance_checked,
        acceptance_unchecked=acceptance_total - acceptance_checked,
    )
    return record, issues


def parse_active_directory(
    repo_root: Path = DEFAULT_REPO_ROOT,
) -> tuple[list[ActiveTaskRecord], list[ParseIssue]]:
    """Parse all task markdown files inside tasks/active/."""

    active_dir = repo_root / "tasks" / "active"
    issues: list[ParseIssue] = []
    records: list[ActiveTaskRecord] = []

    if not active_dir.is_dir():
        issues.append(
            ParseIssue("error", "tasks/active", "missing-directory", "tasks/active directory does not exist")
        )
        return records, issues

    seen_ids: dict[str, str] = {}
    for path in sorted(active_dir.glob("*.md")):
        record, file_issues = parse_active_task_file(path, repo_root=repo_root)
        issues.extend(file_issues)
        if record is None:
            continue
        if record.task_id in seen_ids:
            issues.append(
                ParseIssue(
                    "error",
                    record.path,
                    "duplicate-task-id",
                    f"duplicate task ID {record.task_id} also defined in {seen_ids[record.task_id]}",
                )
            )
            continue
        seen_ids[record.task_id] = record.path
        records.append(record)

    return records, issues


def parse_repository_tasks(repo_root: Path = DEFAULT_REPO_ROOT) -> TaskRepositorySnapshot:
    """Parse TODO.md, BACKLOG.md, and tasks/active/ and cross-check consistency."""

    resolved_root = repo_root.resolve()
    todo_items, todo_issues = parse_todo_file(resolved_root)
    backlog_items, backlog_issues = parse_backlog_file(resolved_root)
    active_records, active_issues = parse_active_directory(resolved_root)

    issues: list[ParseIssue] = [*todo_issues, *backlog_issues, *active_issues]
    active_by_id: dict[str, ActiveTaskRecord] = {rec.task_id: rec for rec in active_records}
    todo_by_id: dict[str, QueueTaskItem] = {}

    for item in todo_items:
        if item.active_file and not (resolved_root / item.active_file).is_file():
            issues.append(
                ParseIssue(
                    "error",
                    f"{item.source}:{item.line}",
                    "missing-active-file-ref",
                    f"referenced active task file does not exist: {item.active_file}",
                )
            )
        if not item.task_id:
            continue
        if item.task_id in todo_by_id:
            issues.append(
                ParseIssue(
                    "error",
                    f"{item.source}:{item.line}",
                    "duplicate-todo-task-id",
                    f"duplicate task ID {item.task_id} in {item.source}",
                )
            )
            continue
        todo_by_id[item.task_id] = item

        active_rec = active_by_id.get(item.task_id)
        if active_rec is not None:
            if item.checked and active_rec.state != "DONE":
                issues.append(
                    ParseIssue(
                        "error",
                        f"{item.source}:{item.line}",
                        "state-mismatch",
                        f"TODO.md marks {item.task_id} checked [x] but {active_rec.path} state is {active_rec.state}",
                    )
                )
            elif not item.checked and active_rec.state == "DONE":
                issues.append(
                    ParseIssue(
                        "error",
                        f"{item.source}:{item.line}",
                        "state-mismatch",
                        f"TODO.md leaves {item.task_id} unchecked [ ] but {active_rec.path} state is DONE",
                    )
                )

    merged_index: dict[str, UnifiedTaskState] = {}
    all_ids = sorted(set(todo_by_id.keys()) | set(active_by_id.keys()))
    for tid in all_ids:
        t_item = todo_by_id.get(tid)
        a_rec = active_by_id.get(tid)
        effective_state = a_rec.state if a_rec is not None else (t_item.inferred_state if t_item else "UNKNOWN")
        title = a_rec.title if a_rec is not None else (t_item.title if t_item else tid)
        merged_index[tid] = UnifiedTaskState(
            task_id=tid,
            effective_state=effective_state,
            title=title,
            todo_item=t_item,
            active_record=a_rec,
        )

    return TaskRepositorySnapshot(
        repo_root=str(resolved_root),
        todo_items=tuple(todo_items),
        backlog_items=tuple(backlog_items),
        active_tasks=tuple(active_records),
        tasks_by_id=merged_index,
        issues=tuple(issues),
    )


def check_task_dependencies(snapshot: TaskRepositorySnapshot) -> tuple[ParseIssue, ...]:
    """Validate the task dependency graph: missing, self, circular, unsatisfied (T011).

    - missing-dependency (error): a task depends on an unknown Task ID.
    - self-dependency (error): a task depends on itself.
    - circular-dependency (error): the dependency graph contains a cycle.
    - unsatisfied-dependency (warning): an ACTIVE/TESTING/REVIEW task whose
      dependency is not yet DONE.
    """

    issues: list[ParseIssue] = []
    tasks = snapshot.tasks_by_id

    def deps_of(task_id: str) -> tuple[str, ...]:
        record = tasks[task_id].active_record
        return record.dependencies if record is not None else ()

    for task_id in sorted(tasks):
        for dep in deps_of(task_id):
            if dep == task_id:
                issues.append(
                    ParseIssue("error", task_id, "self-dependency", f"{task_id} depends on itself")
                )
            elif dep not in tasks:
                issues.append(
                    ParseIssue(
                        "error",
                        task_id,
                        "missing-dependency",
                        f"{task_id} depends on unknown task {dep}",
                    )
                )

    white, gray, black = 0, 1, 2
    color: dict[str, int] = {task_id: white for task_id in tasks}
    stack: list[str] = []

    def visit(node: str) -> None:
        color[node] = gray
        stack.append(node)
        for dep in deps_of(node):
            if dep not in tasks or dep == node:
                continue
            if color[dep] == gray:
                cycle = stack[stack.index(dep) :] + [dep]
                issues.append(
                    ParseIssue(
                        "error",
                        node,
                        "circular-dependency",
                        "dependency cycle: " + " -> ".join(cycle),
                    )
                )
            elif color[dep] == white:
                visit(dep)
        stack.pop()
        color[node] = black

    for task_id in sorted(tasks):
        if color[task_id] == white:
            visit(task_id)

    active_states = {"ACTIVE", "TESTING", "REVIEW"}
    for task_id in sorted(tasks):
        entry = tasks[task_id]
        if entry.effective_state not in active_states:
            continue
        for dep in deps_of(task_id):
            dep_entry = tasks.get(dep)
            if dep_entry is not None and dep_entry.effective_state != "DONE":
                issues.append(
                    ParseIssue(
                        "warning",
                        task_id,
                        "unsatisfied-dependency",
                        (
                            f"{task_id} is {entry.effective_state} but dependency "
                            f"{dep} is {dep_entry.effective_state}"
                        ),
                    )
                )

    return tuple(issues)


def check_blocked_handling(snapshot: TaskRepositorySnapshot) -> tuple[ParseIssue, ...]:
    """Surface failure/blocked handling gaps (T013).

    A BLOCKED task should declare the dependency that unblocks it; otherwise the
    orchestrator has no actionable signal. Emits a warning (not an error) so it
    stays visible without blocking the queue.
    """

    issues: list[ParseIssue] = []
    for entry in sorted(snapshot.tasks_by_id.values(), key=lambda item: item.task_id):
        if entry.effective_state != "BLOCKED":
            continue
        record = entry.active_record
        deps = record.dependencies if record is not None else ()
        if not deps:
            issues.append(
                ParseIssue(
                    "warning",
                    entry.task_id,
                    "blocked-without-dependency",
                    f"{entry.task_id} is BLOCKED but declares no dependency to resolve it",
                )
            )
    return tuple(issues)


def _format_summary(snapshot: TaskRepositorySnapshot) -> str:
    summary = snapshot.summary_counts()
    lines = [
        f"Repository: {snapshot.repo_root}",
        (
            f"TODO items: {summary['todo_total']} ({summary['todo_checked']} checked) | "
            f"BACKLOG items: {summary['backlog_total']} ({summary['backlog_checked']} checked) | "
            f"Active records: {summary['active_records_total']}"
        ),
        f"States: {summary['states']}",
        f"Issues: {summary['error_count']} error(s), {summary['warning_count']} warning(s)",
    ]
    for issue in snapshot.issues:
        lines.append(f"  [{issue.severity.upper()}] {issue.location} ({issue.code}): {issue.message}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for inspecting parsed task state."""

    parser = argparse.ArgumentParser(
        description="Parse TODO.md, BACKLOG.md, and tasks/active/ into structured task state."
    )
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--json", action="store_true", help="Print full parsed snapshot as JSON.")
    parser.add_argument("--task", default=None, help="Inspect a single Task ID (e.g. T010).")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any parse or cross-source consistency error is detected.",
    )
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Also validate the task dependency graph (missing/self/circular/unsatisfied).",
    )
    parser.add_argument(
        "--check-blocked",
        action="store_true",
        help="Also report BLOCKED tasks that declare no unblocking dependency.",
    )
    parser.add_argument(
        "--open-identity-debt",
        action="store_true",
        help="Open an identity-debt entry (tasks/audit/identity-debt.jsonl) for each "
        "non-canonical task ID seen. Opt-in so test runs do not mutate the ledger.",
    )
    args = parser.parse_args(argv)

    snapshot = parse_repository_tasks(args.repo_root)
    dependency_issues = check_task_dependencies(snapshot) if args.check_deps else ()
    blocked_issues = check_blocked_handling(snapshot) if args.check_blocked else ()

    if args.open_identity_debt:
        from identity_debt import open_identity_debt  # local import to avoid cycle

        actor = os.environ.get("TASK_ACTOR", "kilo")
        seen: set[str] = set()
        for issue in snapshot.issues:
            if issue.code != "non-canonical-task-id":
                continue
            match = LEGACY_TASK_ID_SEARCH_RE.search(issue.message)
            if not match:
                continue
            non_canonical = match.group(0)
            if non_canonical in seen:
                continue
            seen.add(non_canonical)
            open_identity_debt(
                non_canonical,
                {"type": "parse", "ref": issue.location},
                repo_root=args.repo_root,
                opened_by=actor,
            )

    if args.task:
        entry = snapshot.tasks_by_id.get(args.task)
        if entry is None:
            print(f"Task not found: {args.task}", file=sys.stderr)
            return 1
        if args.json:
            payload = entry.to_dict()
            if args.check_deps:
                payload["dependency_issues"] = [issue.to_dict() for issue in dependency_issues]
            if args.check_blocked:
                payload["blocked_issues"] = [issue.to_dict() for issue in blocked_issues]
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(f"{entry.task_id}: state={entry.effective_state} title={entry.title}")
            for issue in dependency_issues:
                if issue.location == args.task:
                    print(f"  [{issue.severity.upper()}] {issue.code}: {issue.message}")
            for issue in blocked_issues:
                if issue.location == args.task:
                    print(f"  [{issue.severity.upper()}] {issue.code}: {issue.message}")
        if args.strict and (snapshot.errors or any(i.severity == "error" for i in dependency_issues)):
            return 1
        return 0

    if args.json:
        payload = snapshot.to_dict()
        if args.check_deps:
            payload["dependency_issues"] = [issue.to_dict() for issue in dependency_issues]
        if args.check_blocked:
            payload["blocked_issues"] = [issue.to_dict() for issue in blocked_issues]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(_format_summary(snapshot))
        for issue in dependency_issues:
            print(f"  [{issue.severity.upper()}] {issue.location} ({issue.code}): {issue.message}")
        for issue in blocked_issues:
            print(f"  [{issue.severity.upper()}] {issue.location} ({issue.code}): {issue.message}")

    if args.strict and (
        snapshot.errors or any(issue.severity == "error" for issue in dependency_issues)
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
