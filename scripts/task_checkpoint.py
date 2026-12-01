#!/usr/bin/env python3
"""Checkpoint and rollback for autonomous coding tasks (T004).

This is repository tooling, not runtime application code. Nothing in the
application imports it and CI never runs it. It is invoked explicitly by an
agent that is about to make a risky change, per `.agents/RULES.md` Git rules.

Design constraints that come from governance, not from preference:

1. **Content snapshot, not history manipulation.** Checkpoints copy the bytes of
   the explicitly scoped paths into a store outside the working tree and restore
   those bytes back. The tool never runs `git reset --hard`, `git clean`,
   `git checkout --`, force-push, or any other destructive Git command. The only
   Git commands used are read-only: `rev-parse HEAD`, `branch --show-current`,
   `status --porcelain -z --untracked-files=all`, `ls-files -z`, and
   `diff --cached --name-only -z`.
2. **Explicit scope.** Only paths named on the command line are snapshotted and
   only paths recorded in the manifest are restored. Paths outside the
   repository, directories, and secret-bearing files are refused.
3. **The store is never inside the repository.** Checkpoint artefacts must not
   appear in `git status` and must not be able to be committed by accident.
4. **Rollback failure is never hidden.** A rollback that cannot finish raises
   `RollbackError` with `status` `failed` or `partial`, the failed paths, and
   `manual_intervention_required: true`. The CLI turns that into a dedicated
   non-zero exit code. There is no path in this module where a failed rollback
   is reported as success.
5. **BLOCKED must not leave uncontrolled changes.** `blocked_check` reports
   caller-named paths that still differ from their checkpoint or from HEAD,
   and fails closed over the whole checkpoint scope: every uncommitted
   change inside a checkpoint scope directory that the checkpoint does not
   cover is reported as uncontrolled, whether or not the caller named it.
   It exits non-zero. Resolving that is either restoring the checkpoint or
   recording an explicit acknowledgement. This is enforcement of the
   existing governance rules, not a new approval gate.

Usage:

    python3 scripts/task_checkpoint.py create --task T004 --path docs/a.md
    python3 scripts/task_checkpoint.py list
    python3 scripts/task_checkpoint.py verify --id CP-...
    python3 scripts/task_checkpoint.py restore --id CP-... --reason manual
    python3 scripts/task_checkpoint.py run-validation --id CP-... -- python3 -m unittest
    python3 scripts/task_checkpoint.py rollback --id CP-... --cause worker-failure
    python3 scripts/task_checkpoint.py blocked-check --task T004 --path docs/a.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable, Sequence

SCHEMA = "vitanusa.checkpoint.v1"
BASELINE_FORMAT_Z_V1 = "porcelain-z-v1"
DEFAULT_STORE = Path.home() / ".local" / "state" / "vitanusa-agent" / "checkpoints"
ID_PREFIX = "CP"

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_ROLLBACK_FAILED = 3
EXIT_BLOCKED = 4
EXIT_DRIFT = 5

SENSITIVE_NAMES = frozenset({".env", ".env.local", ".env.production"})
SENSITIVE_SUFFIXES = frozenset({".pem", ".key"})
BULK_IGNORED_DIRS = frozenset(
    {
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "dist",
    }
)
TASK_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
SHA256_HEX_PATTERN = re.compile(r"[0-9a-f]{64}\Z")
VALID_UNMERGED_STATUS_CODES = frozenset({"DD", "AU", "UD", "UA", "DU", "AA", "UU"})
VALID_GIT_STATUS_CODES = frozenset(
    {"??", "!!"}
    | VALID_UNMERGED_STATUS_CODES
    | {f" {y}" for y in ("M", "T", "A", "D", "R", "C")}
    | {f"{x}{y}" for x in ("M", "T", "A", "R", "C") for y in (" ", "M", "T", "D")}
    | {"D "}
)

RESTORE_REASONS = ("manual", "worker-failure", "validation-failure", "blocked")
ROLLBACK_CAUSES = ("worker-failure", "validation-failure", "blocked")


class CheckpointError(Exception):
    """A checkpoint or restore request cannot be honoured as asked."""


class RollbackError(CheckpointError):
    """A rollback started but did not fully succeed.

    This exception is the mechanism that keeps rollback failure visible. It
    carries a machine-readable report and is never swallowed by this module.
    """

    def __init__(self, report: "RollbackReport") -> None:
        super().__init__(report.summary())
        self.report = report


@dataclass(frozen=True)
class FileSnapshot:
    """State of one scoped path at checkpoint time."""

    path: str
    kind: str
    mode: str
    digest: str | None
    blob: str | None
    size: int | None
    link_target: str | None = None


@dataclass(frozen=True)
class GitState:
    """Read-only view of the repository at checkpoint time."""

    head: str | None
    branch: str | None
    status_porcelain: tuple[str, ...]
    ignored_porcelain: tuple[str, ...] = ()
    ignored_digests: tuple[tuple[str, str], ...] = ()
    status_entries: tuple[tuple[str, str], ...] = ()
    protected_ignored_markers: tuple[str, ...] = ()
    protected_status_markers: tuple[tuple[str, str], ...] = ()
    baseline_format: str = "legacy"
    baseline_load_issues: tuple[str, ...] = ()


@dataclass(frozen=True)
class Checkpoint:
    """Manifest of one checkpoint."""

    checkpoint_id: str
    task_id: str
    created_at: str
    store: str
    repo_root: str
    note: str
    git: GitState
    entries: tuple[FileSnapshot, ...]

    def to_json(self) -> str:
        safe_git, _ = _sanitize_git_state(self.git, record_modern_issues=True)
        safe_issues = list(
            dict.fromkeys(_sanitize_issue_message(item) for item in safe_git.baseline_load_issues)
        )
        payload = asdict(self)
        payload["schema"] = SCHEMA
        payload["git"] = {
            "head": safe_git.head,
            "branch": safe_git.branch,
            "baseline_format": safe_git.baseline_format,
            "status_porcelain": list(safe_git.status_porcelain),
            "status_entries": [list(item) for item in safe_git.status_entries],
            "ignored_porcelain": list(safe_git.ignored_porcelain),
            "ignored_digests": [list(item) for item in safe_git.ignored_digests],
            "protected_ignored_markers": list(safe_git.protected_ignored_markers),
            "protected_status_markers": [
                list(item) for item in safe_git.protected_status_markers
            ],
            "baseline_load_issues": safe_issues,
        }
        payload["entries"] = [asdict(entry) for entry in self.entries]
        return json.dumps(payload, indent=2, sort_keys=True) + "\n"


@dataclass(frozen=True)
class RestoreReport:
    """Outcome of a restore or rollback attempt."""

    checkpoint_id: str
    task_id: str
    reason: str
    status: str
    restored: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()
    failed: tuple[str, ...] = ()
    failures: tuple[str, ...] = ()
    manual_intervention_required: bool = False
    notes: tuple[str, ...] = ()

    def summary(self) -> str:
        return (
            f"rollback {self.checkpoint_id} status={self.status} "
            f"reason={self.reason} restored={len(self.restored)} "
            f"removed={len(self.removed)} failed={list(self.failed)}"
        )

    def to_json(self) -> str:
        payload = {
            "schema": "vitanusa.restore-report.v1",
            "checkpoint_id": self.checkpoint_id,
            "task_id": self.task_id,
            "reason": self.reason,
            "status": self.status,
            "restored": list(self.restored),
            "removed": list(self.removed),
            "unchanged": list(self.unchanged),
            "failed": list(self.failed),
            "failures": list(self.failures),
            "manual_intervention_required": self.manual_intervention_required,
            "notes": list(self.notes),
        }
        return json.dumps(payload, indent=2, sort_keys=True) + "\n"


@dataclass(frozen=True)
class BlockedReport:
    """Outcome of a BLOCKED-state cleanliness check."""

    task_id: str
    status: str
    uncontrolled: tuple[str, ...] = ()
    checkpointed: tuple[str, ...] = ()
    clean: tuple[str, ...] = ()
    head_clean: tuple[str, ...] = ()
    acknowledgement: str | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def has_uncontrolled_changes(self) -> bool:
        return bool(self.uncontrolled)

    def to_json(self) -> str:
        payload = {
            "schema": "vitanusa.blocked-report.v1",
            "task_id": self.task_id,
            "status": self.status,
            "uncontrolled": list(self.uncontrolled),
            "checkpointed": list(self.checkpointed),
            "clean": list(self.clean),
            "head_clean": list(self.head_clean),
            "acknowledgement": self.acknowledgement,
            "notes": list(self.notes),
        }
        return json.dumps(payload, indent=2, sort_keys=True) + "\n"


@dataclass(frozen=True)
class ValidationOutcome:
    """Outcome of running a validation command under rollback protection."""

    checkpoint_id: str
    task_id: str
    command: tuple[str, ...]
    exit_code: int
    status: str
    restore: RestoreReport | None = None

    def to_json(self) -> str:
        payload = {
            "schema": "vitanusa.validation-outcome.v1",
            "checkpoint_id": self.checkpoint_id,
            "task_id": self.task_id,
            "command": list(self.command),
            "exit_code": self.exit_code,
            "status": self.status,
            "restore": json.loads(self.restore.to_json()) if self.restore else None,
        }
        return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def _is_sensitive(relative: Path | PurePosixPath) -> bool:
    name = relative.name.lower()
    if name in SENSITIVE_NAMES or name.startswith(".env."):
        return True
    return relative.suffix.lower() in SENSITIVE_SUFFIXES


def _is_valid_git_status_code(xy: str) -> bool:
    return isinstance(xy, str) and xy in VALID_GIT_STATUS_CODES


def _is_valid_marker(marker: str) -> bool:
    return isinstance(marker, str) and bool(SHA256_HEX_PATTERN.fullmatch(marker))


def _redacted_sensitive_label(relative: str) -> str:
    """Return an opaque, path-only label for runtime reports without exposing raw filenames."""

    return f"<redacted-sensitive:{_protected_path_marker(relative)[:12]}>"


def _path_is_sensitive(path: str) -> bool:
    """True if `path` (including legacy quoted/escaped or rename syntax) refers to a sensitive file."""

    if not isinstance(path, str):
        return False
    segments = path.split(" -> ") if " -> " in path else [path]
    for segment in segments:
        cleaned = segment.strip()
        if not cleaned:
            continue
        candidates = {
            cleaned.rstrip("/"),
            cleaned.replace('\\"', '"').strip('"').rstrip("/"),
        }
        for candidate in candidates:
            if candidate and _is_sensitive(PurePosixPath(candidate)):
                return True
    return False


def _line_contains_sensitive_path(line: str) -> bool:
    """True when a porcelain status line references a sensitive filename."""

    if not isinstance(line, str):
        return False
    if len(line) >= 4 and line[2] == " ":
        if _path_is_sensitive(line[3:]):
            return True
    if _path_is_sensitive(line):
        return True
    for token in line.split():
        if _path_is_sensitive(token):
            return True
    return False


def _text_mentions_sensitive_path(text: str) -> bool:
    """True if arbitrary diagnostic/issue text contains a sensitive filename token."""

    if not isinstance(text, str) or not text:
        return False
    if _line_contains_sensitive_path(text):
        return True
    for token in text.split():
        cleaned = token.strip(".,;:()[]{}'\"")
        if cleaned and _path_is_sensitive(cleaned):
            return True
    return False


def _sanitize_issue_message(message: str) -> str:
    """Ensure persisted baseline_load_issues entries never disclose sensitive filenames."""

    text = message.strip() if isinstance(message, str) else ""
    if not text:
        return "malformed baseline_load_issues entry"
    if _text_mentions_sensitive_path(text):
        return "redacted baseline load issue involving sensitive path"
    return text


def _sanitize_diagnostic_message(error: BaseException) -> str:
    """Return a concise exception diagnostic without exposing raw sensitive filenames."""

    raw = str(error).strip()
    if not raw:
        return type(error).__name__
    if _text_mentions_sensitive_path(raw):
        return (
            f"{type(error).__name__}: repository state classification error "
            "(diagnostic redacted to avoid exposing sensitive path)"
        )
    return f"{type(error).__name__}: {raw}"


def _normalise_git_path(path: str) -> str:
    """Normalise a Git POSIX path without stripping whitespace, quotes, or dir slash."""

    trailing_slash = path.endswith("/")
    stripped = path.rstrip("/")
    if not stripped:
        return ""
    normalised = PurePosixPath(stripped).as_posix()
    return f"{normalised}/" if trailing_slash else normalised


def _validate_git_path(raw_path: str) -> tuple[str | None, str | None]:
    """Validate a Git relative path before and after normalisation without exposing raw path text."""

    if not isinstance(raw_path, str) or not raw_path:
        return None, "empty path"
    if "\x00" in raw_path:
        return None, "NUL byte in path"
    if raw_path.startswith("/"):
        return None, "absolute path is not allowed"
    if raw_path.endswith("//"):
        return None, "trailing double slash is not allowed"
    raw_stripped = raw_path.rstrip("/")
    if not raw_stripped:
        return None, "path becomes empty after stripping trailing slashes"
    raw_parts = raw_stripped.split("/")
    if any(part in {"", ".", ".."} for part in raw_parts):
        return None, "unsafe or non-canonical path component before normalisation"

    normalised = _normalise_git_path(raw_path)
    if not normalised or normalised.startswith("/"):
        return None, "path becomes empty or absolute after normalisation"
    norm_stripped = normalised.rstrip("/")
    if not norm_stripped or norm_stripped == ".":
        return None, "path resolves to empty or current directory after normalisation"
    norm_pure = PurePosixPath(norm_stripped)
    if norm_pure.is_absolute() or not norm_pure.parts:
        return None, "invalid normalised path"
    if any(part in {"", ".", ".."} for part in norm_pure.parts):
        return None, "unsafe normalised path component"
    if normalised != raw_path:
        return None, "path changed under normalisation"
    return normalised, None


def _bulk_ignored_root(relative: str) -> str | None:
    """Return the enclosing bulk-ignored directory prefix (e.g. '.venv/'), or None."""

    stripped = relative.rstrip("/")
    if not stripped:
        return None
    parts = PurePosixPath(stripped).parts
    for index, part in enumerate(parts):
        if part in BULK_IGNORED_DIRS:
            return "/".join(parts[: index + 1]) + "/"
    return None


def _is_bulk_ignored(relative: str) -> bool:
    return _bulk_ignored_root(relative) is not None


def _protected_path_marker(relative: str) -> str:
    """Return an opaque manifest marker for a protected path without storing its name."""

    return _sha256(f"protected-path:{relative}".encode("utf-8"))


def _parse_porcelain_z(raw: str) -> tuple[tuple[str, str], ...]:
    """Parse `git status --porcelain -z` into lossless `(xy, path)` pairs."""

    if not raw:
        return ()
    tokens = raw.split("\0")
    if tokens and tokens[-1] == "":
        tokens.pop()
    entries: list[tuple[str, str]] = []
    index = 0
    while index < len(tokens):
        record = tokens[index]
        index += 1
        if not record:
            continue
        if len(record) < 4 or record[2] != " ":
            raise CheckpointError("malformed git status --porcelain -z record")
        xy = record[:2]
        if not _is_valid_git_status_code(xy):
            raise CheckpointError(f"invalid git status code in --porcelain -z record: {xy!r}")
        path, path_error = _validate_git_path(record[3:])
        if path_error is not None or path is None:
            raise CheckpointError(
                f"invalid path in git status --porcelain -z record: {path_error}"
            )
        entries.append((xy, path))
        if "R" in xy or "C" in xy:
            if index >= len(tokens):
                raise CheckpointError(
                    "incomplete rename/copy record in git status -z"
                )
            index += 1
    return tuple(entries)


def _parse_nul_paths(raw: str) -> list[str]:
    """Parse NUL-delimited Git path output (`-z`) without losing special characters."""

    if not raw:
        return []
    tokens = raw.split("\0")
    if tokens and tokens[-1] == "":
        tokens.pop()
    paths: list[str] = []
    for token in tokens:
        if not token:
            continue
        normalised = _normalise_git_path(token)
        if normalised:
            paths.append(normalised)
    return paths


def _run_git_or_raise(repo_root: Path, arguments: Sequence[str]) -> str:
    """Run a read-only Git command and raise CheckpointError on failure.

    All safety-critical Git queries use this helper so a Git error can never be
    silently treated as a clean tree or "no changes found".
    """

    try:
        completed = subprocess.run(
            ["git", *arguments],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        raise CheckpointError(
            f"git {' '.join(arguments)} failed: {error}"
        ) from error
    if completed.returncode != 0:
        raise CheckpointError(
            f"git {' '.join(arguments)} failed with exit code {completed.returncode}: "
            f"{completed.stderr.strip()}"
        )
    return completed.stdout


def _fingerprint_ignored_path(repo_root: Path, candidate: str) -> str:
    """Fingerprint one non-sensitive, non-bulk ignored file or symlink; fail closed."""

    target = repo_root / candidate
    try:
        if target.is_symlink():
            link_target = os.readlink(target)
            return _sha256(link_target.encode("utf-8"))
        if target.is_file():
            return _sha256(target.read_bytes())
        raise CheckpointError(
            f"cannot fingerprint ignored baseline path {candidate}: "
            "not a regular file or symlink"
        )
    except CheckpointError:
        raise
    except OSError as error:
        raise CheckpointError(
            f"cannot fingerprint ignored baseline path {candidate}: {error}"
        ) from error


def read_git_state(
    repo_root: Path,
    *,
    scope_directories: Sequence[str] | None = None,
) -> GitState:
    """Collect the read-only Git facts recorded with every checkpoint.

    Required Git baseline queries fail closed (`CheckpointError`). Sensitive
    files (`.env`, `.env.*`, `*.pem`, `*.key`)—whether ignored or reported by
    `git status`—are never read, content-hashed, or recorded by raw filename
    in the manifest; only opaque path markers (`protected_ignored_markers` and
    `protected_status_markers`) are stored so pre-existing protected paths stay
    excluded from purge decisions. Bulk ignored directories (`.venv`, `venv`,
    `node_modules`, `__pycache__`, `.pytest_cache`, `.mypy_cache`,
    `.ruff_cache`, `dist`) are recorded at directory level only and never
    recursively fingerprinted.
    """

    head = _run_git_or_raise(repo_root, ["rev-parse", "HEAD"]).strip()
    if not head:
        raise CheckpointError("git rev-parse HEAD returned empty output")
    branch_raw = _run_git_or_raise(repo_root, ["branch", "--show-current"]).strip()
    branch = branch_raw or None
    status_raw = _run_git_or_raise(
        repo_root, ["status", "--porcelain", "-z", "--untracked-files=all"]
    )
    raw_status_entries = _parse_porcelain_z(status_raw)
    status_entries_public: list[tuple[str, str]] = []
    protected_status_markers: list[tuple[str, str]] = []
    protected_status_seen: set[tuple[str, str]] = set()
    for xy, path in raw_status_entries:
        if _is_sensitive(PurePosixPath(path.rstrip("/"))):
            marker_entry = (xy, _protected_path_marker(path))
            if marker_entry not in protected_status_seen:
                protected_status_seen.add(marker_entry)
                protected_status_markers.append(marker_entry)
            continue
        status_entries_public.append((xy, path))
    status_entries = tuple(status_entries_public)
    status_porcelain = tuple(f"{xy} {path}" for xy, path in status_entries)

    directories = list(scope_directories) if scope_directories is not None else ["."]
    ignored_raw = _run_git_or_raise(
        repo_root,
        [
            "ls-files",
            "-z",
            "--others",
            "--ignored",
            "--exclude-standard",
            "--directory",
            "--",
            *directories,
        ],
    )
    ignored_candidates = _parse_nul_paths(ignored_raw)

    ignored_recorded: list[str] = []
    ignored_seen: set[str] = set()
    ignored_digests: list[tuple[str, str]] = []
    protected_markers: list[str] = []
    protected_seen: set[str] = set()

    for candidate in ignored_candidates:
        bulk_root = _bulk_ignored_root(candidate)
        if bulk_root is not None:
            if bulk_root not in ignored_seen:
                ignored_seen.add(bulk_root)
                ignored_recorded.append(bulk_root)
            continue
        if _is_sensitive(PurePosixPath(candidate.rstrip("/"))):
            marker = _protected_path_marker(candidate)
            if marker not in protected_seen:
                protected_seen.add(marker)
                protected_markers.append(marker)
            continue
        if candidate.endswith("/"):
            if candidate not in ignored_seen:
                ignored_seen.add(candidate)
                ignored_recorded.append(candidate)
            continue
        if candidate not in ignored_seen:
            ignored_seen.add(candidate)
            ignored_recorded.append(candidate)
        digest = _fingerprint_ignored_path(repo_root, candidate)
        ignored_digests.append((candidate, digest))

    return GitState(
        head=head,
        branch=branch,
        status_porcelain=status_porcelain,
        ignored_porcelain=tuple(ignored_recorded),
        ignored_digests=tuple(ignored_digests),
        status_entries=status_entries,
        protected_ignored_markers=tuple(protected_markers),
        protected_status_markers=tuple(protected_status_markers),
        baseline_format=BASELINE_FORMAT_Z_V1,
    )


def _validate_repo_root(repo_root: Path) -> Path:
    root = repo_root.resolve()
    if not root.is_dir():
        raise CheckpointError(f"repository root does not exist: {root}")
    return root


def _validate_store(store: Path, root: Path) -> Path:
    resolved = store.expanduser()
    try:
        resolved = resolved.resolve()
    except OSError as error:  # pragma: no cover - unusual filesystem failure
        raise CheckpointError(f"cannot resolve checkpoint store {store}: {error}") from error
    if _is_within(resolved, root):
        raise CheckpointError(
            "checkpoint store must live outside the repository working tree so "
            f"checkpoint artefacts never appear in git status: {resolved}"
        )
    return resolved


def resolve_repo_for_checkpoint(
    checkpoint: Checkpoint,
    repo_root: Path | str | None = None,
    *,
    allow_repo_mismatch: bool = False,
) -> Path:
    """Resolve the repository a checkpoint may be applied to.

    A checkpoint is bound to the repository it was recorded from. Applying it
    somewhere else would write recorded content into an unrelated working tree,
    so a mismatch is refused unless the caller opts in explicitly.
    """

    recorded = Path(checkpoint.repo_root).resolve()
    if repo_root is None:
        if not recorded.is_dir():
            raise CheckpointError(
                f"checkpoint {checkpoint.checkpoint_id} was recorded for {recorded}, "
                "which no longer exists"
            )
        return recorded

    requested = _validate_repo_root(Path(repo_root))
    if requested == recorded:
        return requested
    if not allow_repo_mismatch:
        raise CheckpointError(
            f"checkpoint {checkpoint.checkpoint_id} belongs to {recorded}, not {requested}; "
            "run the command from the recorded repository or pass "
            "allow_repo_mismatch=True deliberately"
        )
    return requested


def resolve_scoped_path(root: Path, raw_path: str) -> Path:
    """Resolve one scoped path and refuse anything unsafe or out of scope.

    The parent directory chain is resolved so a symlinked directory cannot
    escape the repository, while the final component is kept unresolved so a
    symlink stays a symlink instead of silently becoming its target.
    """

    root_resolved = root.resolve()
    candidate = Path(raw_path)
    raw = candidate if candidate.is_absolute() else root_resolved / candidate
    normalised = Path(os.path.abspath(os.path.normpath(str(raw))))
    try:
        relative = normalised.relative_to(root_resolved)
    except ValueError:
        raise CheckpointError(f"path is outside the repository: {raw_path}")
    if not relative.parts:
        raise CheckpointError("the repository root itself cannot be scoped")

    parent = root_resolved
    for part in relative.parts[:-1]:
        parent /= part
        if parent.is_symlink():
            raise CheckpointError(
                f"scoped path has a symlinked parent: {relative.as_posix()}"
            )

    absolute = normalised
    if _is_sensitive(relative):
        raise CheckpointError("refusing to snapshot a secret-bearing path")
    if absolute.is_dir():
        raise CheckpointError(
            f"scoped path is a directory, name each file explicitly: {relative.as_posix()}"
        )
    return absolute


def _write_file(target: Path, data: bytes, mode: int | None) -> None:
    """Write bytes to target, replacing the file atomically where possible."""

    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(dir=str(target.parent), prefix=".task-checkpoint-")
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(temporary_path, mode)
        os.replace(temporary_path, target)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def _snapshot_one(root: Path, absolute: Path, blob_dir: Path) -> FileSnapshot:
    relative = absolute.relative_to(root.resolve()).as_posix()
    if not absolute.exists() and not absolute.is_symlink():
        return FileSnapshot(
            path=relative,
            kind="absent",
            mode="",
            digest=None,
            blob=None,
            size=None,
        )

    if absolute.is_symlink():
        link_target = os.readlink(absolute)
        payload = link_target.encode("utf-8")
        return FileSnapshot(
            path=relative,
            kind="symlink",
            mode="",
            digest=_sha256(payload),
            blob=None,
            size=len(payload),
            link_target=link_target,
        )

    data = absolute.read_bytes()
    digest = _sha256(data)
    blob_dir.mkdir(parents=True, exist_ok=True)
    blob_path = blob_dir / digest
    if not blob_path.exists():
        blob_path.write_bytes(data)
    return FileSnapshot(
        path=relative,
        kind="file",
        mode=oct(absolute.stat().st_mode & 0o777),
        digest=digest,
        blob=digest,
        size=len(data),
    )


def create_checkpoint(
    repo_root: Path | str,
    store: Path | str | None = None,
    *,
    task_id: str,
    paths: Iterable[str],
    note: str = "",
) -> Checkpoint:
    """Snapshot the scoped paths and return the stored checkpoint manifest."""

    root = _validate_repo_root(Path(repo_root))
    store_root = _validate_store(Path(store) if store is not None else DEFAULT_STORE, root)

    task = task_id.strip()
    if not TASK_ID_PATTERN.fullmatch(task):
        raise CheckpointError(
            "task id must be a single path-safe identifier using letters, digits, "
            "periods, underscores, or hyphens"
        )

    scoped = [resolve_scoped_path(root, raw) for raw in paths]
    if not scoped:
        raise CheckpointError("at least one --path is required to create a checkpoint")

    root_resolved = root.resolve()
    scope_directories = sorted(
        {
            PurePosixPath(absolute.relative_to(root_resolved).as_posix()).parent.as_posix()
            for absolute in scoped
        }
        or {"."}
    )
    git_state = read_git_state(root, scope_directories=scope_directories)

    checkpoint_id = _next_checkpoint_id(store_root, task)
    blob_dir = store_root / checkpoint_id / "blobs"
    blob_dir.mkdir(parents=True, exist_ok=True)

    entries = tuple(_snapshot_one(root, absolute, blob_dir) for absolute in scoped)

    checkpoint = Checkpoint(
        checkpoint_id=checkpoint_id,
        task_id=task,
        created_at=_utc_now(),
        store=str(store_root),
        repo_root=str(root),
        note=note,
        git=git_state,
        entries=entries,
    )
    manifest_path = store_root / checkpoint_id / "manifest.json"
    manifest_path.write_text(checkpoint.to_json(), encoding="utf-8")
    return checkpoint


def _next_checkpoint_id(store_root: Path, task_id: str) -> str:
    prefix = f"{ID_PREFIX}-{task_id}-"
    highest = 0
    if store_root.is_dir():
        for child in store_root.iterdir():
            name = child.name
            if not name.startswith(prefix) or not child.is_dir():
                continue
            suffix = name[len(prefix) :]
            if suffix.isdigit():
                highest = max(highest, int(suffix))
    return f"{prefix}{highest + 1:03d}"


def list_checkpoints(store: Path | str | None = None) -> list[Checkpoint]:
    """Return every readable checkpoint in the store, newest identifier last."""

    store_root = Path(store).expanduser() if store is not None else DEFAULT_STORE
    if not store_root.is_dir():
        return []
    checkpoints = []
    for child in sorted(store_root.iterdir()):
        manifest = child / "manifest.json"
        if not manifest.is_file():
            continue
        try:
            checkpoints.append(load_checkpoint(manifest.read_text(encoding="utf-8")))
        except CheckpointError:
            continue
    return checkpoints


def _sanitize_git_state(
    git_state: GitState,
    *,
    record_modern_issues: bool = False,
) -> tuple[GitState, tuple[str, ...]]:
    """Redact any raw sensitive filenames from GitState without reading file contents.

    Sensitive paths in `status_entries`, `status_porcelain`, `ignored_porcelain`,
    and `ignored_digests` are stripped and replaced with opaque path-only markers
    (`protected_status_markers` / `protected_ignored_markers`) when their status
    code and path can be safely validated. Legacy digests for sensitive ignored
    files are always dropped.
    """

    issues = list(git_state.baseline_load_issues)
    is_modern = git_state.baseline_format == BASELINE_FORMAT_Z_V1

    protected_status_list: list[tuple[str, str]] = []
    protected_status_seen: set[tuple[str, str]] = set()
    for xy, marker in git_state.protected_status_markers:
        entry = (xy, marker)
        if entry not in protected_status_seen:
            protected_status_seen.add(entry)
            protected_status_list.append(entry)

    protected_ignored_list: list[str] = []
    protected_ignored_seen: set[str] = set()
    for marker in git_state.protected_ignored_markers:
        if marker not in protected_ignored_seen:
            protected_ignored_seen.add(marker)
            protected_ignored_list.append(marker)

    def _add_status_marker(xy: str, path: str) -> None:
        if not _is_valid_git_status_code(xy):
            issues.append("sensitive baseline status entry has invalid git status code")
            return
        normalised, path_error = _validate_git_path(path)
        if path_error is not None or normalised is None:
            issues.append(f"sensitive baseline status entry has invalid path: {path_error}")
            return
        marker_entry = (xy, _protected_path_marker(normalised))
        if marker_entry not in protected_status_seen:
            protected_status_seen.add(marker_entry)
            protected_status_list.append(marker_entry)

    def _add_ignored_marker(path: str) -> None:
        normalised, path_error = _validate_git_path(path)
        if path_error is not None or normalised is None:
            issues.append(f"sensitive baseline ignored path is invalid: {path_error}")
            return
        marker = _protected_path_marker(normalised)
        if marker not in protected_ignored_seen:
            protected_ignored_seen.add(marker)
            protected_ignored_list.append(marker)

    clean_status_entries: list[tuple[str, str]] = []
    for xy, path in git_state.status_entries:
        if _path_is_sensitive(path):
            _add_status_marker(xy, path)
            if record_modern_issues and is_modern:
                issues.append(
                    "modern baseline contained unsafe raw sensitive status_entries item"
                )
            continue
        clean_status_entries.append((xy, path))

    clean_status_porcelain: list[str] = []
    for line in git_state.status_porcelain:
        if _line_contains_sensitive_path(line):
            if record_modern_issues and is_modern:
                issues.append(
                    "modern baseline contained unsafe raw sensitive status_porcelain line"
                )
            if len(line) >= 4 and line[2] == " ":
                xy = line[:2]
                raw_candidate = line[3:]
                if _is_ambiguous_legacy_porcelain_path(raw_candidate):
                    issues.append(
                        "baseline contained ambiguous legacy quoted/escaped sensitive status line"
                    )
                else:
                    candidate = (
                        raw_candidate.split(" -> ", 1)[1]
                        if " -> " in raw_candidate
                        else raw_candidate
                    )
                    if _path_is_sensitive(candidate):
                        _add_status_marker(xy, candidate)
                    else:
                        issues.append(
                            "baseline contained sensitive rename/status line requiring manual review"
                        )
            else:
                issues.append("baseline contained malformed sensitive status line")
            continue
        clean_status_porcelain.append(line)

    clean_ignored_porcelain: list[str] = []
    for item in git_state.ignored_porcelain:
        if _path_is_sensitive(item):
            _add_ignored_marker(item)
            if record_modern_issues and is_modern:
                issues.append(
                    "modern baseline contained unsafe raw sensitive ignored_porcelain item"
                )
            continue
        clean_ignored_porcelain.append(item)

    clean_ignored_digests: list[tuple[str, str]] = []
    for path, digest in git_state.ignored_digests:
        if _path_is_sensitive(path):
            _add_ignored_marker(path)
            if record_modern_issues and is_modern:
                issues.append(
                    "modern baseline contained unsafe raw sensitive ignored_digests item"
                )
            continue
        clean_ignored_digests.append((path, digest))

    deduped_issues = tuple(dict.fromkeys(_sanitize_issue_message(item) for item in issues))
    sanitized = GitState(
        head=git_state.head,
        branch=git_state.branch,
        status_porcelain=tuple(clean_status_porcelain),
        ignored_porcelain=tuple(clean_ignored_porcelain),
        ignored_digests=tuple(clean_ignored_digests),
        status_entries=tuple(clean_status_entries),
        protected_ignored_markers=tuple(protected_ignored_list),
        protected_status_markers=tuple(protected_status_list),
        baseline_format=git_state.baseline_format,
        baseline_load_issues=deduped_issues,
    )
    return sanitized, deduped_issues


def load_checkpoint(raw: str) -> Checkpoint:
    """Parse a manifest document into a `Checkpoint`."""

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        raise CheckpointError(f"checkpoint manifest is not valid JSON: {error}") from error
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA:
        raise CheckpointError(f"checkpoint manifest schema must be {SCHEMA}")

    git_payload = payload.get("git")
    if git_payload is None:
        git_payload = {}
    if not isinstance(git_payload, dict):
        raise CheckpointError("checkpoint manifest git metadata must be a JSON object")
    entries_payload = payload.get("entries") or []
    try:
        entries = tuple(
            FileSnapshot(
                path=str(entry["path"]),
                kind=str(entry["kind"]),
                mode=str(entry.get("mode") or ""),
                digest=entry.get("digest"),
                blob=entry.get("blob"),
                size=entry.get("size"),
                link_target=entry.get("link_target"),
            )
            for entry in entries_payload
        )
    except (KeyError, TypeError) as error:
        raise CheckpointError(f"checkpoint manifest entry is malformed: {error}") from error

    load_issues: list[str] = []
    has_explicit_status_entries = (
        "status_entries" in git_payload
        and isinstance(git_payload.get("status_entries"), list)
    )
    has_explicit_status_porcelain = (
        "status_porcelain" in git_payload
        and isinstance(git_payload.get("status_porcelain"), list)
    )
    raw_baseline_format = git_payload.get("baseline_format")
    if raw_baseline_format == BASELINE_FORMAT_Z_V1:
        if has_explicit_status_entries and has_explicit_status_porcelain:
            baseline_format = BASELINE_FORMAT_Z_V1
        else:
            baseline_format = "incomplete"
            if not has_explicit_status_entries:
                load_issues.append(
                    "checkpoint manifest is missing explicit status_entries metadata; "
                    "baseline completeness cannot be verified"
                )
            if not has_explicit_status_porcelain:
                load_issues.append(
                    "checkpoint manifest is missing explicit status_porcelain metadata; "
                    "baseline completeness cannot be verified"
                )
    elif raw_baseline_format == "incomplete":
        baseline_format = "incomplete"
    elif raw_baseline_format is None or raw_baseline_format == "legacy":
        baseline_format = "legacy"
    else:
        baseline_format = "incomplete"
        load_issues.append("unsupported or malformed checkpoint baseline_format")

    if "baseline_load_issues" in git_payload:
        raw_load_issues = git_payload.get("baseline_load_issues")
        if raw_load_issues is None or not isinstance(raw_load_issues, list):
            load_issues.append(
                "checkpoint manifest baseline_load_issues must be a list of non-empty strings"
            )
        else:
            for idx, item in enumerate(raw_load_issues):
                if not isinstance(item, str) or not item.strip():
                    load_issues.append(f"malformed baseline_load_issues item at index {idx}")
                    continue
                load_issues.append(_sanitize_issue_message(item))
    elif baseline_format == "incomplete" and not load_issues:
        load_issues.append(
            "incomplete checkpoint manifest is missing baseline_load_issues metadata"
        )

    if baseline_format == "incomplete" and not load_issues:
        load_issues.append(
            "incomplete checkpoint manifest cannot establish baseline validity"
        )

    raw_status_entries = git_payload.get("status_entries") if has_explicit_status_entries else []
    raw_status_porcelain = git_payload.get("status_porcelain")
    if raw_status_porcelain is None:
        raw_status_porcelain = []
    elif not isinstance(raw_status_porcelain, list):
        load_issues.append("checkpoint manifest status_porcelain must be a list")
        raw_status_porcelain = []

    raw_protected_status = git_payload.get("protected_status_markers")
    if raw_protected_status is None:
        raw_protected_status = []
    if not isinstance(raw_protected_status, list):
        raise CheckpointError("checkpoint manifest protected_status_markers must be a list")

    raw_protected_ignored = git_payload.get("protected_ignored_markers")
    if raw_protected_ignored is None:
        raw_protected_ignored = []
    elif not isinstance(raw_protected_ignored, list):
        load_issues.append("checkpoint manifest protected_ignored_markers must be a list")
        raw_protected_ignored = []

    raw_ignored_porcelain = git_payload.get("ignored_porcelain")
    if raw_ignored_porcelain is None:
        raw_ignored_porcelain = []
    elif not isinstance(raw_ignored_porcelain, list):
        load_issues.append("checkpoint manifest ignored_porcelain must be a list")
        raw_ignored_porcelain = []

    raw_ignored_digests = git_payload.get("ignored_digests")
    if raw_ignored_digests is None:
        raw_ignored_digests = []
    elif not isinstance(raw_ignored_digests, list):
        load_issues.append("checkpoint manifest ignored_digests must be a list")
        raw_ignored_digests = []

    parsed_status_entries: list[tuple[str, str]] = []
    for idx, item in enumerate(raw_status_entries):
        if (
            not isinstance(item, (list, tuple))
            or len(item) != 2
            or not isinstance(item[0], str)
            or not isinstance(item[1], str)
        ):
            load_issues.append(f"malformed status_entries item at index {idx}")
            continue
        parsed_status_entries.append((item[0], item[1]))

    parsed_status_porcelain: list[str] = []
    for idx, item in enumerate(raw_status_porcelain):
        if not isinstance(item, str):
            load_issues.append(f"malformed status_porcelain item at index {idx}")
            continue
        parsed_status_porcelain.append(item)

    parsed_ignored_porcelain: list[str] = []
    for idx, item in enumerate(raw_ignored_porcelain):
        if not isinstance(item, str):
            load_issues.append(f"malformed ignored_porcelain item at index {idx}")
            continue
        parsed_ignored_porcelain.append(item)

    parsed_ignored_digests: list[tuple[str, str]] = []
    for idx, item in enumerate(raw_ignored_digests):
        if (
            not isinstance(item, (list, tuple))
            or len(item) != 2
            or not isinstance(item[0], str)
            or not isinstance(item[1], str)
        ):
            load_issues.append(f"malformed ignored_digests item at index {idx}")
            continue
        parsed_ignored_digests.append((item[0], item[1]))

    parsed_protected_ignored: list[str] = []
    for idx, item in enumerate(raw_protected_ignored):
        if not isinstance(item, str):
            load_issues.append(f"malformed protected_ignored_markers item at index {idx}")
            continue
        parsed_protected_ignored.append(item)

    parsed_protected_status: list[tuple[str, str]] = []
    for idx, item in enumerate(raw_protected_status):
        if (
            not isinstance(item, (list, tuple))
            or len(item) != 2
            or not isinstance(item[0], str)
            or not isinstance(item[1], str)
        ):
            load_issues.append(f"malformed protected_status_markers item at index {idx}")
            continue
        parsed_protected_status.append((item[0], item[1]))

    raw_head = git_payload.get("head")
    if raw_head is not None and not isinstance(raw_head, str):
        load_issues.append("checkpoint manifest git head must be a string or null")
        raw_head = None

    raw_branch = git_payload.get("branch")
    if raw_branch is not None and not isinstance(raw_branch, str):
        raw_branch = None

    raw_git = GitState(
        head=raw_head,
        branch=raw_branch,
        status_porcelain=tuple(parsed_status_porcelain),
        ignored_porcelain=tuple(parsed_ignored_porcelain),
        ignored_digests=tuple(parsed_ignored_digests),
        status_entries=tuple(parsed_status_entries),
        protected_ignored_markers=tuple(parsed_protected_ignored),
        protected_status_markers=tuple(parsed_protected_status),
        baseline_format=baseline_format,
        baseline_load_issues=tuple(load_issues),
    )
    sanitized_git, _ = _sanitize_git_state(raw_git, record_modern_issues=True)

    return Checkpoint(
        checkpoint_id=str(payload.get("checkpoint_id") or ""),
        task_id=str(payload.get("task_id") or ""),
        created_at=str(payload.get("created_at") or ""),
        store=str(payload.get("store") or ""),
        repo_root=str(payload.get("repo_root") or ""),
        note=str(payload.get("note") or ""),
        git=sanitized_git,
        entries=entries,
    )


def find_checkpoint(checkpoint_id: str, store: Path | str | None = None) -> Checkpoint:
    """Load one checkpoint by identifier."""

    store_root = Path(store).expanduser() if store is not None else DEFAULT_STORE
    manifest = store_root / checkpoint_id / "manifest.json"
    if not manifest.is_file():
        raise CheckpointError(f"unknown checkpoint: {checkpoint_id}")
    return load_checkpoint(manifest.read_text(encoding="utf-8"))


def _read_blob(checkpoint: Checkpoint, entry: FileSnapshot) -> bytes:
    if entry.kind == "symlink":
        return (entry.link_target or "").encode("utf-8")
    if not entry.blob:
        raise CheckpointError(f"checkpoint {checkpoint.checkpoint_id} has no blob for {entry.path}")
    blob_path = Path(checkpoint.store) / checkpoint.checkpoint_id / "blobs" / entry.blob
    try:
        return blob_path.read_bytes()
    except OSError as error:
        raise CheckpointError(f"cannot read stored content for {entry.path}: {error}") from error


def restore_checkpoint(
    checkpoint: Checkpoint,
    repo_root: Path | str | None = None,
    *,
    reason: str = "manual",
    purge_new: bool = False,
    allow_repo_mismatch: bool = False,
    allow_root_scope_purge: bool = False,
) -> RestoreReport:
    """Restore every scoped path of a checkpoint back to its recorded state.

    Raises `RollbackError` when any path could not be restored or failed
    verification. A partially applied restore is reported as `partial`, never
    as success. `purge_new` additionally removes untracked paths that appeared
    inside the checkpoint scope after it was taken; it is off by default so a
    manual restore never deletes work that was not listed in the manifest.
    Purging is skipped, and the skip is reported, when the scope covers the
    repository root unless `allow_root_scope_purge` is set.
    """

    if reason not in RESTORE_REASONS:
        raise CheckpointError(
            f"unknown restore reason {reason!r}; expected one of {list(RESTORE_REASONS)}"
        )

    root = resolve_repo_for_checkpoint(checkpoint, repo_root, allow_repo_mismatch=allow_repo_mismatch)

    restored: list[str] = []
    removed: list[str] = []
    unchanged: list[str] = []
    failed: list[str] = []
    failures: list[str] = []
    notes: list[str] = []

    has_load_issues = bool(checkpoint.git.baseline_load_issues)
    classification_failed = False

    if has_load_issues:
        if not purge_new:
            baseline_note = (
                "restore refused because checkpoint baseline has recorded load issues: "
                + "; ".join(checkpoint.git.baseline_load_issues)
            )
            notes.append(baseline_note)
            failed.append("<baseline>")
            failures.append(f"<baseline>: {baseline_note}")
    else:
        for entry in checkpoint.entries:
            try:
                target = resolve_scoped_path(root, entry.path)
                outcome = _restore_one(checkpoint, entry, target)
            except CheckpointError as error:
                failed.append(entry.path)
                failures.append(f"{entry.path}: {error}")
                continue
            except OSError as error:
                failed.append(entry.path)
                failures.append(f"{entry.path}: {error}")
                continue

            if outcome == "restored":
                restored.append(entry.path)
            elif outcome == "removed":
                removed.append(entry.path)
            else:
                unchanged.append(entry.path)

        # Post-restore index verification: even if working tree content matches the
        # checkpoint, a staged change in the Git index is still worker residue.
        # The tool never runs git reset --hard, so the index must be checked
        # explicitly and reported as a failure when it diverges from HEAD.
        for entry in checkpoint.entries:
            relative = entry.path
            try:
                index_diff = _run_git_or_raise(
                    root, ["diff", "--cached", "--name-only", "-z", "--", relative]
                )
                if _parse_nul_paths(index_diff):
                    if relative not in failed:
                        failed.append(relative)
                        failures.append(
                            f"{relative}: staged change remains in Git index after restore; "
                            "working tree matches checkpoint but index does not"
                        )
            except CheckpointError:
                # A Git error during index verification is a hard failure: we
                # cannot confirm the rollback completed cleanly.
                if relative not in failed:
                    failed.append(relative)
                    failures.append(
                        f"{relative}: git diff --cached failed during post-restore "
                        "index verification; rollback cannot be confirmed clean"
                    )

    if purge_new:
        directories = _scope_directories(checkpoint)
        classification: ScopeChangeClassification | None = None
        try:
            classification = _classify_scope_changes(checkpoint, root)
        except (CheckpointError, OSError) as error:
            classification_failed = True
            diagnostic = _sanitize_diagnostic_message(error)
            failure_note = (
                "scope change classification failed; purge aborted because repository "
                f"state could not be safely verified ({diagnostic})"
            )
            notes.append(failure_note)
            if "<scope-classification>" not in failed:
                failed.append("<scope-classification>")
            failures.append(f"<scope-classification>: {failure_note}")
            if has_load_issues:
                baseline_note = (
                    "checkpoint baseline also has recorded load issues: "
                    + "; ".join(checkpoint.git.baseline_load_issues)
                )
                notes.append(baseline_note)
                failures.append(f"<baseline>: {baseline_note}")

        if classification is not None:
            can_purge_root = (
                "." in directories
                and allow_root_scope_purge
                and classification.baseline_valid
            )

            baseline_note = ""
            if not classification.baseline_valid:
                if "." in directories and allow_root_scope_purge:
                    baseline_note = (
                        "root-scope purge refused because checkpoint baseline is incomplete or ambiguous: "
                        + "; ".join(classification.baseline_issues)
                    )
                else:
                    baseline_note = (
                        "checkpoint baseline validation failed: "
                        + "; ".join(classification.baseline_issues)
                    )
                notes.append(baseline_note)
            elif not can_purge_root:
                if "." in directories:
                    purge_note = (
                        "purge of newly created paths skipped: the checkpoint scope covers "
                        "the repository root, so removing untracked files tree-wide is not "
                        "inside an explicit scope; pass allow_root_scope_purge=True to opt in"
                    )
                else:
                    purge_note = (
                        "purge of newly created paths skipped: checkpoint scope does not cover "
                        "the repository root; subdirectory purge is not supported"
                    )
                notes.append(purge_note)

            # Only newly created, untracked, non-ignored, non-sensitive, non-bulk
            # paths may ever be unlinked, and only when root-scope purge is opted in
            # with a verified complete baseline.
            for relative in classification.new_untracked:
                if not can_purge_root:
                    if relative not in failed:
                        failed.append(relative)
                        failures.append(f"{relative}: {notes[-1]}")
                    continue
                try:
                    target = resolve_scoped_path(root, relative)
                except CheckpointError as error:
                    if relative not in failed:
                        failed.append(relative)
                        failures.append(f"{relative}: {error}")
                    continue
                try:
                    if target.is_dir() and not target.is_symlink():
                        raise CheckpointError("refusing to remove a directory recursively")
                    target.unlink()
                    if target.exists() or target.is_symlink():
                        raise CheckpointError("path still exists after removal")
                except (CheckpointError, OSError) as error:
                    if relative not in failed:
                        failed.append(relative)
                        failures.append(f"{relative}: {error}")
                    continue
                removed.append(relative)

            # Every non-untracked or protected post-checkpoint change is ALWAYS
            # preserved on disk and reported as a failure requiring manual review.
            non_purgeable_groups: tuple[tuple[tuple[str, ...], str], ...] = (
                (
                    classification.staged_new,
                    "staged new file exists in Git index; preserved and never purged",
                ),
                (
                    classification.tracked_out_of_scope,
                    "tracked file outside checkpoint manifest changed after checkpoint; "
                    "preserved and never purged",
                ),
                (
                    classification.ignored_drift,
                    "pre-existing ignored file content changed after checkpoint; "
                    "worker output detected, file preserved",
                ),
                (
                    classification.new_ignored,
                    "ignored path appeared after checkpoint; preserved and never purged",
                ),
                (
                    classification.new_sensitive_ignored,
                    "protected sensitive ignored path appeared after checkpoint; "
                    "preserved and never purged",
                ),
                (
                    classification.ambiguous,
                    "path could not be safely verified as newly created untracked output "
                    "(protected path or incomplete baseline); preserved and never purged",
                ),
            )
            for group_paths, message in non_purgeable_groups:
                for relative in group_paths:
                    if relative not in failed:
                        failed.append(relative)
                        failures.append(f"{relative}: {message}")

            if not classification.baseline_valid:
                failures.append(f"<baseline>: {baseline_note}")
                if not failed:
                    failed.append("<baseline>")

    status = "restored"
    if classification_failed or has_load_issues:
        status = "failed"
    elif failed:
        status = "failed" if not (restored or removed) else "partial"

    manual_required = bool(failed or classification_failed or has_load_issues)
    report = RestoreReport(
        checkpoint_id=checkpoint.checkpoint_id,
        task_id=checkpoint.task_id,
        reason=reason,
        status=status,
        restored=tuple(restored),
        removed=tuple(removed),
        unchanged=tuple(unchanged),
        failed=tuple(failed),
        failures=tuple(failures),
        manual_intervention_required=manual_required,
        notes=tuple(notes),
    )
    if manual_required:
        raise RollbackError(report)
    return report


def _restore_one(checkpoint: Checkpoint, entry: FileSnapshot, target: Path) -> str:
    """Restore a single path and verify the result. Returns the action taken."""

    if entry.kind == "absent":
        if not target.exists() and not target.is_symlink():
            return "unchanged"
        if target.is_dir() and not target.is_symlink():
            raise CheckpointError("target became a directory; refusing to remove it")
        target.unlink()
        if target.exists() or target.is_symlink():
            raise CheckpointError("path still exists after removal")
        return "removed"

    if entry.kind == "symlink":
        if target.is_symlink() and os.readlink(target) == entry.link_target:
            return "unchanged"
        if target.is_dir() and not target.is_symlink():
            raise CheckpointError("target became a directory; refusing to replace it")
        if target.exists() or target.is_symlink():
            target.unlink()
        target.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(entry.link_target or "", target)
        if os.readlink(target) != entry.link_target:
            raise CheckpointError("symlink verification failed after write")
        return "restored"

    expected = _read_blob(checkpoint, entry)
    if entry.digest is not None and _sha256(expected) != entry.digest:
        raise CheckpointError("stored content digest does not match the manifest")

    current: bytes | None
    if target.is_symlink() or not target.is_file():
        current = None
    else:
        current = target.read_bytes()

    if current == expected:
        if entry.mode:
            os.chmod(target, int(entry.mode, 8))
        return "unchanged"

    mode = int(entry.mode, 8) if entry.mode else None
    _write_file(target, expected, mode)

    written = target.read_bytes()
    if _sha256(written) != entry.digest:
        raise CheckpointError("restored content failed digest verification after write")
    return "restored"


def verify_checkpoint(
    checkpoint: Checkpoint,
    repo_root: Path | str | None = None,
    *,
    allow_repo_mismatch: bool = False,
) -> list[str]:
    """Return the scoped paths that no longer match the checkpoint.

    Two kinds of difference count as drift: a recorded path whose content
    changed, and a path that appeared inside a recorded scope directory after
    the checkpoint was taken. File mode/permission changes are also detected.
    """

    root = resolve_repo_for_checkpoint(checkpoint, repo_root, allow_repo_mismatch=allow_repo_mismatch)
    drifted = []
    for entry in checkpoint.entries:
        target = resolve_scoped_path(root, entry.path)
        try:
            if entry.kind == "absent":
                matches = not target.exists() and not target.is_symlink()
            elif entry.kind == "symlink":
                matches = target.is_symlink() and os.readlink(target) == entry.link_target
            else:
                content_matches = target.is_file() and _sha256(target.read_bytes()) == entry.digest
                mode_matches = True
                if content_matches and entry.mode:
                    try:
                        current_mode = oct(target.stat().st_mode & 0o777)
                        mode_matches = current_mode == entry.mode
                    except OSError:
                        mode_matches = False
                matches = content_matches and mode_matches
        except OSError:
            matches = False
        if not matches:
            drifted.append(entry.path)
    return drifted + discover_new_paths(checkpoint, root)


def _scope_directories(checkpoint: Checkpoint) -> list[str]:
    """Directories covered by the checkpoint, derived from its entries."""

    directories = {PurePosixPath(entry.path).parent.as_posix() for entry in checkpoint.entries}
    return sorted(directories or {"."})


@dataclass(frozen=True)
class ScopeChangeClassification:
    """Explicit classification of post-checkpoint changes inside checkpoint scope.

    Only `new_untracked` paths may be deleted when `purge_new=True` and
    `allow_root_scope_purge=True` and `baseline_valid` is True. Every other
    category is never deleted by purge and is reported for manual intervention.
    """

    baseline_valid: bool
    baseline_issues: tuple[str, ...]
    new_untracked: tuple[str, ...]
    staged_new: tuple[str, ...]
    tracked_out_of_scope: tuple[str, ...]
    new_ignored: tuple[str, ...]
    new_sensitive_ignored: tuple[str, ...]
    ignored_drift: tuple[str, ...]
    ambiguous: tuple[str, ...]

    @property
    def all_detected(self) -> list[str]:
        combined = (
            set(self.new_untracked)
            | set(self.staged_new)
            | set(self.tracked_out_of_scope)
            | set(self.new_ignored)
            | set(self.new_sensitive_ignored)
            | set(self.ignored_drift)
            | set(self.ambiguous)
        )
        return sorted(combined)


def _matches_directory_prefix(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path.startswith(prefix) or f"{path}/" == prefix for prefix in prefixes)


def _is_ambiguous_legacy_porcelain_path(raw_candidate: str) -> bool:
    """True when a legacy non-`-z` porcelain path uses quoting or escaping."""

    return '"' in raw_candidate or "\\" in raw_candidate


def _baseline_status_entries(checkpoint: Checkpoint) -> tuple[tuple[tuple[str, str], ...], tuple[str, ...]]:
    """Return `(entries, baseline_issues)` from the checkpoint's Git baseline.

    Only manifests explicitly marked with `baseline_format == BASELINE_FORMAT_Z_V1`,
    a valid Git HEAD, valid status codes and normalised paths, valid protected
    markers, and an exact compatibility projection between `status_entries` and
    `status_porcelain` can establish baseline completeness for destructive
    root-scope purge. Legacy, incomplete, inconsistent, or malformed manifests
    always report `baseline_issues` so root-scope purge fails closed.
    """

    issues: list[str] = list(checkpoint.git.baseline_load_issues)
    if not isinstance(checkpoint.git.head, str) or not checkpoint.git.head.strip():
        issues.append("checkpoint baseline has no recorded Git HEAD")

    if checkpoint.git.baseline_format == BASELINE_FORMAT_Z_V1:
        entries: list[tuple[str, str]] = []
        expected_porcelain: list[str] = []
        for idx, (xy, path) in enumerate(checkpoint.git.status_entries):
            if not _is_valid_git_status_code(xy):
                issues.append(f"malformed baseline status code at index {idx}: {xy!r}")
                continue
            normalised, path_error = _validate_git_path(path)
            if path_error is not None or normalised is None:
                issues.append(f"invalid baseline status path at index {idx}: {path_error}")
                continue
            if _path_is_sensitive(normalised):
                issues.append(
                    f"unsafe raw sensitive baseline status path at index {idx}"
                )
                continue
            entries.append((xy, normalised))
            expected_porcelain.append(f"{xy} {normalised}")

        if tuple(expected_porcelain) != checkpoint.git.status_porcelain:
            issues.append(
                "modern baseline status_entries and status_porcelain representations do not match"
            )

        for idx, (xy, marker) in enumerate(checkpoint.git.protected_status_markers):
            if not _is_valid_git_status_code(xy) or not _is_valid_marker(marker):
                issues.append(
                    f"malformed protected baseline status marker at index {idx}"
                )

        for idx, marker in enumerate(checkpoint.git.protected_ignored_markers):
            if not _is_valid_marker(marker):
                issues.append(
                    f"malformed protected baseline ignored marker at index {idx}"
                )

        return tuple(entries), tuple(dict.fromkeys(issues))

    # Legacy or incomplete baseline: completeness cannot be assumed merely from
    # a valid Git HEAD or an empty status list, so record an explicit issue that
    # forces root-scope purge to fail closed.
    if checkpoint.git.baseline_format == "incomplete":
        if not any("status_entries" in item or "status_porcelain" in item for item in issues):
            issues.append(
                "checkpoint manifest is missing explicit status_entries metadata; "
                "baseline completeness cannot be verified"
            )
    else:
        issues.append(
            "legacy checkpoint manifest lacks fail-closed porcelain-z baseline "
            "metadata; completeness cannot be verified for root-scope purge"
        )

    legacy_entries: list[tuple[str, str]] = []
    for idx, line in enumerate(checkpoint.git.status_porcelain):
        if len(line) < 4 or line[2] != " ":
            issues.append(f"malformed legacy baseline status line at index {idx}")
            continue
        xy = line[:2]
        if not _is_valid_git_status_code(xy):
            issues.append(
                f"invalid git status code in legacy baseline at index {idx}: {xy!r}"
            )
            continue
        raw_candidate = line[3:]
        if _is_ambiguous_legacy_porcelain_path(raw_candidate):
            issues.append(
                f"ambiguous legacy quoted/escaped path cannot be reliably decoded at index {idx}"
            )
            continue
        candidate = raw_candidate
        if " -> " in candidate:
            candidate = candidate.split(" -> ", 1)[1]
        normalised, path_error = _validate_git_path(candidate)
        if path_error is not None or normalised is None:
            issues.append(
                f"invalid path in legacy baseline status line at index {idx}: {path_error}"
            )
            continue
        if _path_is_sensitive(normalised):
            issues.append(
                f"unsafe raw sensitive legacy baseline status line at index {idx}"
            )
            continue
        legacy_entries.append((xy, normalised))
    return tuple(legacy_entries), tuple(dict.fromkeys(issues))


def _status_entries_in_directories(
    root: Path, directories: Sequence[str]
) -> tuple[tuple[str, str], ...]:
    """List `(xy, path)` entries for all uncommitted/untracked paths in `directories`."""

    status_raw = _run_git_or_raise(
        root,
        ["status", "--porcelain", "-z", "--untracked-files=all", "--", *directories],
    )
    return _parse_porcelain_z(status_raw)


def _ignored_in_directories(root: Path, directories: Sequence[str]) -> list[str]:
    """List ignored paths inside `directories` with directory collapsing."""

    ignored_raw = _run_git_or_raise(
        root,
        [
            "ls-files",
            "-z",
            "--others",
            "--ignored",
            "--exclude-standard",
            "--directory",
            "--",
            *directories,
        ],
    )
    return _parse_nul_paths(ignored_raw)


def _is_baseline_untracked_path(
    path: str,
    baseline_untracked_exact: set[str],
    baseline_untracked_dirs: tuple[str, ...],
) -> bool:
    return path in baseline_untracked_exact or _matches_directory_prefix(
        path, baseline_untracked_dirs
    )


def _is_preexisting_protected_status_path(
    checkpoint: Checkpoint,
    xy: str,
    path: str,
    *,
    baseline_valid: bool,
) -> bool:
    """Return True iff `path` is a pre-existing protected sensitive status path.

    Unified policy used by both `_classify_scope_changes` and `blocked_check`:
    - Fails closed (`False`) when baseline validation failed or markers are invalid.
    - Matches `(xy, marker)` against `protected_status_markers` for all Git status
      codes (`A `, ` M`, `??`, etc.), and additionally matches
      `protected_ignored_markers` when `xy == "??"`.
    - Uses path-only markers and never reads or hashes sensitive file contents.
    """

    if not baseline_valid:
        return False
    if not _is_sensitive(PurePosixPath(path.rstrip("/"))):
        return False
    if not _is_valid_git_status_code(xy):
        return False
    marker = _protected_path_marker(path)
    valid_status_markers = {
        (code, value)
        for code, value in checkpoint.git.protected_status_markers
        if _is_valid_git_status_code(code) and _is_valid_marker(value)
    }
    if (xy, marker) in valid_status_markers:
        return True
    if xy == "??":
        valid_ignored_markers = {
            value
            for value in checkpoint.git.protected_ignored_markers
            if _is_valid_marker(value)
        }
        if marker in valid_ignored_markers:
            return True
    return False


def _classify_scope_changes(
    checkpoint: Checkpoint,
    root: Path,
) -> ScopeChangeClassification:
    """Classify all post-checkpoint working-tree and ignored changes in scope.

    Performs one fail-closed Git status query and one fail-closed ignored-file
    query over the checkpoint scope directories, keeping purge-eligible
    untracked paths strictly separate from tracked files, staged additions,
    ignored files, sensitive paths, bulk ignored directories, and paths with
    incomplete or ambiguous baselines.
    """

    recorded = {entry.path for entry in checkpoint.entries}
    directories = _scope_directories(checkpoint)

    baseline_entries, baseline_issues = _baseline_status_entries(checkpoint)
    baseline_valid = not baseline_issues

    baseline_status_paths = {path for _, path in baseline_entries}
    baseline_untracked_exact = {
        path for xy, path in baseline_entries if xy == "??" and not path.endswith("/")
    }
    baseline_untracked_dirs = tuple(
        path for xy, path in baseline_entries if xy == "??" and path.endswith("/")
    )

    baseline_ignored_exact = {
        _normalise_git_path(item)
        for item in checkpoint.git.ignored_porcelain
        if item and not item.endswith("/")
    }
    baseline_ignored_dirs = tuple(
        _normalise_git_path(item)
        for item in checkpoint.git.ignored_porcelain
        if item and item.endswith("/")
    )
    baseline_digests = dict(checkpoint.git.ignored_digests)
    baseline_protected_markers = {
        marker
        for marker in checkpoint.git.protected_ignored_markers
        if _is_valid_marker(marker)
    }

    def _is_baseline_ignored(path: str) -> bool:
        return path in baseline_ignored_exact or _matches_directory_prefix(
            path, baseline_ignored_dirs
        )

    current_status_entries = _status_entries_in_directories(root, directories)
    current_ignored_raw = _ignored_in_directories(root, directories)

    new_untracked: set[str] = set()
    staged_new: set[str] = set()
    tracked_out_of_scope: set[str] = set()
    new_ignored: set[str] = set()
    new_sensitive_ignored: set[str] = set()
    ignored_drift: set[str] = set()
    ambiguous: set[str] = set()

    for xy, path in current_status_entries:
        if path in recorded:
            continue
        is_sensitive_path = _is_sensitive(PurePosixPath(path.rstrip("/")))
        if is_sensitive_path:
            if _is_preexisting_protected_status_path(
                checkpoint, xy, path, baseline_valid=baseline_valid
            ):
                continue
            label = _redacted_sensitive_label(path)
            if xy == "??" or not baseline_valid:
                ambiguous.add(label)
            elif xy[0] == "A":
                staged_new.add(label)
            else:
                tracked_out_of_scope.add(label)
            continue

        if xy == "??":
            if (
                _is_baseline_untracked_path(
                    path, baseline_untracked_exact, baseline_untracked_dirs
                )
                or path in baseline_status_paths
                or _is_baseline_ignored(path)
            ):
                continue
            if (
                not baseline_valid
                or path.endswith("/")
                or _is_bulk_ignored(path)
            ):
                ambiguous.add(path)
            else:
                new_untracked.add(path)
            continue

        # Tracked or staged entry (never eligible for purge).
        if path in baseline_status_paths:
            continue
        if xy[0] == "A":
            staged_new.add(path)
        else:
            tracked_out_of_scope.add(path)

    for candidate in current_ignored_raw:
        if candidate in recorded:
            continue
        bulk_root = _bulk_ignored_root(candidate)
        if bulk_root is not None:
            if _is_baseline_ignored(bulk_root) or _is_baseline_ignored(candidate):
                continue
            new_ignored.add(bulk_root)
            continue
        if _is_sensitive(PurePosixPath(candidate.rstrip("/"))):
            marker = _protected_path_marker(candidate)
            if (
                baseline_valid
                and (marker in baseline_protected_markers or _is_baseline_ignored(candidate))
            ):
                continue
            new_sensitive_ignored.add(_redacted_sensitive_label(candidate))
            continue
        if candidate.endswith("/"):
            if _is_baseline_ignored(candidate):
                continue
            new_ignored.add(candidate)
            continue
        if candidate in baseline_digests:
            current_digest = _fingerprint_ignored_path(root, candidate)
            if current_digest != baseline_digests[candidate]:
                ignored_drift.add(candidate)
            continue
        if _is_baseline_ignored(candidate):
            continue
        new_ignored.add(candidate)

    return ScopeChangeClassification(
        baseline_valid=baseline_valid,
        baseline_issues=baseline_issues,
        new_untracked=tuple(sorted(new_untracked)),
        staged_new=tuple(sorted(staged_new)),
        tracked_out_of_scope=tuple(sorted(tracked_out_of_scope)),
        new_ignored=tuple(sorted(new_ignored)),
        new_sensitive_ignored=tuple(sorted(new_sensitive_ignored)),
        ignored_drift=tuple(sorted(ignored_drift)),
        ambiguous=tuple(sorted(ambiguous)),
    )


def discover_new_paths(
    checkpoint: Checkpoint,
    repo_root: Path | str | None = None,
    *,
    allow_repo_mismatch: bool = False,
) -> list[str]:
    """Return paths that appeared or changed in the scope after the checkpoint.

    Includes newly created untracked files, staged additions, tracked changes
    outside the checkpoint manifest, newly created ignored files, and
    pre-existing non-excluded ignored files whose content changed. Paths that
    existed in the baseline or are explicitly recorded in the manifest are
    excluded. Sensitive ignored files and bulk ignored directories are never
    read or fingerprinted.
    """

    root = resolve_repo_for_checkpoint(checkpoint, repo_root, allow_repo_mismatch=allow_repo_mismatch)
    return _classify_scope_changes(checkpoint, root).all_detected


def rollback(
    checkpoint: Checkpoint,
    cause: str,
    repo_root: Path | str | None = None,
    *,
    detail: str = "",
    purge_new: bool = True,
    allow_repo_mismatch: bool = False,
    allow_root_scope_purge: bool = False,
) -> RestoreReport:
    """Roll a checkpoint back after a worker, validation, or BLOCKED failure.

    Rollback means returning to the recorded state, so it removes paths that
    appeared inside the checkpoint scope after it was taken. Files that were
    already untracked at checkpoint time are never removed, and a scope that
    covers the repository root is never purged without an explicit opt-in.
    """

    if cause not in ROLLBACK_CAUSES:
        raise CheckpointError(
            f"unknown rollback cause {cause!r}; expected one of {list(ROLLBACK_CAUSES)}"
        )
    report = restore_checkpoint(
        checkpoint,
        repo_root,
        reason=cause,
        purge_new=purge_new,
        allow_repo_mismatch=allow_repo_mismatch,
        allow_root_scope_purge=allow_root_scope_purge,
    )
    if detail:
        report = RestoreReport(
            checkpoint_id=report.checkpoint_id,
            task_id=report.task_id,
            reason=f"{report.reason}: {detail}",
            status=report.status,
            restored=report.restored,
            removed=report.removed,
            unchanged=report.unchanged,
            failed=report.failed,
            failures=report.failures,
            manual_intervention_required=report.manual_intervention_required,
            notes=report.notes,
        )
    return report


@dataclass(frozen=True)
class WorkerSession:
    """Context manager for a worker session with automatic rollback on failure.

    Usage:
        with worker_session(checkpoint, task_id, paths) as session:
            do_risky_work()
            # If an exception is raised, rollback is automatic
            # If no exception, session.checkpoint can be used for manual
            # restore/verify if needed

    The session creates a checkpoint on entry if none is provided, and on
    any exception it triggers a rollback with cause "worker-failure".
    """

    checkpoint: Checkpoint
    task_id: str
    paths: tuple[str, ...]
    repo_root: Path
    store: Path
    created_checkpoint: bool = False

    def __enter__(self) -> "WorkerSession":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object | None,
    ) -> bool:
        if exc_type is not None:
            # An exception occurred - trigger automatic rollback
            try:
                rollback(
                    self.checkpoint,
                    "worker-failure",
                    self.repo_root,
                    detail=f"{exc_type.__name__}: {exc_val}",
                    purge_new=True,
                    allow_root_scope_purge=False,
                )
            except RollbackError:
                # Rollback itself failed - propagate both errors
                raise
            except Exception:
                # Unexpected error during rollback - propagate
                raise
            # Return False to propagate the original exception
            return False
        return True


def create_worker_session(
    repo_root: Path | str,
    store: Path | str | None = None,
    *,
    task_id: str,
    paths: Iterable[str],
    note: str = "worker session",
) -> WorkerSession:
    """Create a worker session with an initial checkpoint.

    This is the recommended way to run worker tasks that need automatic
    rollback on failure. The returned context manager will:
    1. Create a checkpoint on entry
    2. On any exception, automatically rollback with cause "worker-failure"
    3. On success, leave the checkpoint available for manual restore/verify

    Example:
        session = create_worker_session(repo, store, task_id="T004", paths=["a.txt"])
        with session:
            risky_operation()
        # If we reach here, no rollback was needed
    """
    root = _validate_repo_root(Path(repo_root))
    store_root = _validate_store(Path(store) if store is not None else DEFAULT_STORE, root)

    scoped_paths = tuple(str(resolve_scoped_path(root, raw).relative_to(root.resolve())) for raw in paths)
    if not scoped_paths:
        raise CheckpointError("at least one --path is required for a worker session")

    checkpoint = create_checkpoint(root, store_root, task_id=task_id, paths=paths, note=note)

    return WorkerSession(
        checkpoint=checkpoint,
        task_id=task_id,
        paths=scoped_paths,
        repo_root=root,
        store=store_root,
        created_checkpoint=True,
    )


def run_guarded_validation(
    checkpoint: Checkpoint,
    command: Sequence[str],
    repo_root: Path | str | None = None,
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    allow_repo_mismatch: bool = False,
    allow_root_scope_purge: bool = False,
) -> ValidationOutcome:
    """Run a validation command and roll back when it fails.

    A zero exit code means the validation passed and nothing was restored. Any
    non-zero exit code triggers a rollback whose reason is `validation-failure`.
    If the validation command cannot be started (e.g. executable not found),
    a rollback is also triggered. A rollback that itself fails raises
    `RollbackError` so the caller cannot mistake a failed validation for a
    clean rollback.
    """

    if not command:
        raise CheckpointError("a validation command is required")

    root = resolve_repo_for_checkpoint(checkpoint, repo_root, allow_repo_mismatch=allow_repo_mismatch)

    try:
        completed = runner(list(command), cwd=str(root), check=False, capture_output=True, text=True)
    except Exception as exc:
        # Validation command could not be started (e.g., FileNotFoundError,
        # PermissionError, OSError). Trigger rollback and report the failure.
        report = restore_checkpoint(
            checkpoint,
            root,
            reason="validation-failure",
            purge_new=True,
            allow_root_scope_purge=allow_root_scope_purge,
        )
        return ValidationOutcome(
            checkpoint_id=checkpoint.checkpoint_id,
            task_id=checkpoint.task_id,
            command=tuple(command),
            exit_code=-1,
            status="rolled-back",
            restore=report,
        )

    if completed.returncode == 0:
        return ValidationOutcome(
            checkpoint_id=checkpoint.checkpoint_id,
            task_id=checkpoint.task_id,
            command=tuple(command),
            exit_code=0,
            status="passed",
        )

    report = restore_checkpoint(
        checkpoint,
        root,
        reason="validation-failure",
        purge_new=True,
        allow_root_scope_purge=allow_root_scope_purge,
    )
    return ValidationOutcome(
        checkpoint_id=checkpoint.checkpoint_id,
        task_id=checkpoint.task_id,
        command=tuple(command),
        exit_code=completed.returncode,
        status="rolled-back",
        restore=report,
    )


def find_latest_checkpoint(
    task_id: str,
    store: Path | str | None = None,
    *,
    paths: Iterable[str] | None = None,
) -> Checkpoint | None:
    """Return the newest checkpoint of a task, optionally covering `paths`."""

    wanted = {Path(raw).as_posix() for raw in paths} if paths is not None else None
    candidates = [
        checkpoint
        for checkpoint in list_checkpoints(store)
        if checkpoint.task_id == task_id
    ]
    if wanted is not None:
        candidates = [
            checkpoint
            for checkpoint in candidates
            if wanted.issubset({entry.path for entry in checkpoint.entries})
        ]
    if not candidates:
        return None
    return sorted(candidates, key=lambda checkpoint: checkpoint.checkpoint_id)[-1]


def blocked_check(
    repo_root: Path | str,
    store: Path | str | None = None,
    *,
    task_id: str,
    paths: Iterable[str],
    acknowledgement: str | None = None,
) -> BlockedReport:
    """Report whether BLOCKED would leave scoped changes uncontrolled.

    A scoped path counts as controlled when it matches a checkpoint of the same
    task, when it has no uncommitted difference against HEAD, or when the caller
    records an explicit acknowledgement naming that path set.

    If a path is not covered by any checkpoint (never snapshotted), it is
    treated as uncontrolled unless it has no difference from HEAD.

    The check fails closed over the whole checkpoint scope: every
    uncommitted change inside a checkpoint scope directory that the
    checkpoint does not cover is reported as uncontrolled, whether or
    not the caller named it. Files that were already untracked when the
    checkpoint was taken are not worker output and stay unreported.
    """

    root = _validate_repo_root(Path(repo_root))
    store_root = Path(store).expanduser() if store is not None else DEFAULT_STORE

    scoped = [resolve_scoped_path(root, raw) for raw in paths]
    if not scoped:
        raise CheckpointError("at least one --path is required for a BLOCKED check")

    latest = find_latest_checkpoint(task_id, store_root)
    if latest is not None:
        latest_root = resolve_repo_for_checkpoint(latest)
        if latest_root != root:
            raise CheckpointError(
                f"checkpoint {latest.checkpoint_id} belongs to {latest_root}, not {root}; "
                "run the BLOCKED check for the repository that recorded it"
            )

    relative_paths = [absolute.relative_to(root.resolve()).as_posix() for absolute in scoped]
    drifted = set(verify_checkpoint(latest)) if latest is not None else set()
    # Paths recorded in the latest checkpoint
    checkpointed_paths = {entry.path for entry in latest.entries} if latest is not None else set()

    controlled_by_checkpoint: list[str] = []
    uncovered: list[str] = []
    clean: list[str] = []
    uncontrolled: list[str] = []

    for relative in relative_paths:
        if latest is not None and relative in checkpointed_paths:
            if relative not in drifted:
                controlled_by_checkpoint.append(relative)
                continue
            # Path is in checkpoint but has drift - it's uncontrolled
            uncontrolled.append(relative)
            continue
        # Path is not covered by checkpoint
        uncovered.append(relative)
        # If it has no difference from HEAD, it's clean; otherwise uncontrolled
        if not _has_uncommitted_difference(root, relative):
            clean.append(relative)
            continue
        uncontrolled.append(relative)

    # Fail closed over the whole checkpoint scope. A change inside a
    # checkpoint scope directory that the caller did not name is still
    # uncontrolled worker output unless the checkpoint covers it or it
    # already existed, untracked, when the checkpoint was taken.
    scope_detected: list[str] = []
    if latest is not None:
        classified = {*controlled_by_checkpoint, *clean, *uncontrolled}
        baseline_entries, baseline_issues = _baseline_status_entries(latest)
        baseline_valid = not baseline_issues
        baseline_untracked_exact = {
            path for xy, path in baseline_entries if xy == "??" and not path.endswith("/")
        }
        baseline_untracked_dirs = tuple(
            path for xy, path in baseline_entries if xy == "??" and path.endswith("/")
        )
        for xy, changed in _status_entries_in_directories(root, _scope_directories(latest)):
            if _is_sensitive(PurePosixPath(changed.rstrip("/"))):
                if _is_preexisting_protected_status_path(
                    latest, xy, changed, baseline_valid=baseline_valid
                ):
                    continue
                label = _redacted_sensitive_label(changed)
                if label not in classified and label not in uncontrolled:
                    uncontrolled.append(label)
                    scope_detected.append(label)
                continue
            if (
                _is_baseline_untracked_path(
                    changed, baseline_untracked_exact, baseline_untracked_dirs
                )
                or changed in classified
            ):
                continue
            uncontrolled.append(changed)
            scope_detected.append(changed)

    acknowledged = bool(acknowledgement and acknowledgement.strip())
    if acknowledged:
        status = "acknowledged"
    elif uncontrolled:
        status = "uncontrolled-changes"
    else:
        status = "clear"

    notes: list[str] = []
    if acknowledged:
        notes.append(
            "uncontrolled scoped changes accepted by explicit acknowledgement; "
            "this is not a PASS of the governance checklist"
        )
    if latest is None:
        notes.append(f"no checkpoint found for task {task_id} in {store_root}")
    if uncovered:
        notes.append(f"paths not covered by checkpoint: {', '.join(sorted(uncovered))}")
    if scope_detected:
        notes.append(
            "uncontrolled changes detected inside the checkpoint scope: "
            + ", ".join(sorted(scope_detected))
        )

    return BlockedReport(
        task_id=task_id,
        status=status,
        uncontrolled=tuple(uncontrolled),
        checkpointed=tuple(controlled_by_checkpoint),
        clean=tuple(clean),
        head_clean=tuple(clean),
        acknowledgement=acknowledgement if acknowledged else None,
        notes=tuple(notes),
    )


def _has_uncommitted_difference(root: Path, relative: str) -> bool:
    """True when the path differs from HEAD, including being untracked or absent.

    Fails closed (`CheckpointError`) if Git cannot be queried, so a Git error
    can never be misreported as a clean working tree.
    """

    tracked_raw = _run_git_or_raise(root, ["ls-files", "-z", "--", relative])
    if not _parse_nul_paths(tracked_raw):
        return True
    status_raw = _run_git_or_raise(
        root, ["status", "--porcelain", "-z", "--untracked-files=all", "--", relative]
    )
    return bool(_parse_porcelain_z(status_raw))


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser."""

    parser = argparse.ArgumentParser(
        prog="task_checkpoint.py",
        description="Checkpoint, restore, and roll back scoped autonomous-coding changes.",
    )
    parser.add_argument(
        "--store",
        type=Path,
        default=None,
        help=f"checkpoint store directory (default: {DEFAULT_STORE})",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create", help="snapshot the scoped paths")
    create.add_argument("--task", required=True, help="task id, for example T004")
    create.add_argument("--path", action="append", default=[], required=True, help="scoped path")
    create.add_argument("--note", default="", help="short note recorded in the manifest")
    create.add_argument("--repo", type=Path, default=None, help="repository root override")

    listing = subparsers.add_parser("list", help="list stored checkpoints")
    listing.add_argument("--task", default=None, help="filter by task id")

    verify = subparsers.add_parser("verify", help="report drift against a checkpoint")
    verify.add_argument("--id", required=True, dest="checkpoint_id")

    restore = subparsers.add_parser("restore", help="restore a checkpoint")
    restore.add_argument("--id", required=True, dest="checkpoint_id")
    restore.add_argument("--reason", default="manual", choices=list(RESTORE_REASONS))
    restore.add_argument(
        "--purge-new",
        action="store_true",
        help="also remove untracked paths that appeared in the scope after the checkpoint",
    )
    restore.add_argument(
        "--allow-root-purge",
        action="store_true",
        help="permit purging untracked paths tree-wide when the scope covers the repository root",
    )

    rollback_parser = subparsers.add_parser("rollback", help="roll a checkpoint back")
    rollback_parser.add_argument("--id", required=True, dest="checkpoint_id")
    rollback_parser.add_argument("--cause", required=True, choices=list(ROLLBACK_CAUSES))
    rollback_parser.add_argument("--detail", default="", help="short failure detail")
    rollback_parser.add_argument(
        "--allow-root-purge",
        action="store_true",
        help="permit purging untracked paths tree-wide when the scope covers the repository root",
    )

    validation = subparsers.add_parser(
        "run-validation", help="run a validation command and roll back on failure"
    )
    validation.add_argument("--id", required=True, dest="checkpoint_id")
    validation.add_argument("--allow-root-purge", action="store_true")
    validation.add_argument("validation_command", nargs=argparse.REMAINDER, help="command to run")

    blocked = subparsers.add_parser(
        "blocked-check", help="report uncontrolled scoped changes before BLOCKED"
    )
    blocked.add_argument("--task", required=True)
    blocked.add_argument("--path", action="append", default=[], required=True)
    blocked.add_argument(
        "--acknowledge",
        default=None,
        help="explicit written acknowledgement that the changes stay as they are",
    )
    blocked.add_argument("--repo", type=Path, default=None)

    return parser


def _repo_root_for(arguments: argparse.Namespace) -> Path:
    override = getattr(arguments, "repo", None)
    if override is not None:
        return Path(override)
    return Path(__file__).resolve().parent.parent


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""

    parser = build_parser()
    arguments = parser.parse_args(list(argv) if argv is not None else None)
    store = arguments.store

    try:
        if arguments.command == "create":
            checkpoint = create_checkpoint(
                _repo_root_for(arguments),
                store,
                task_id=arguments.task,
                paths=arguments.path,
                note=arguments.note,
            )
            sys.stdout.write(checkpoint.to_json())
            return EXIT_OK

        if arguments.command == "list":
            checkpoints = [
                checkpoint
                for checkpoint in list_checkpoints(store)
                if arguments.task is None or checkpoint.task_id == arguments.task
            ]
            sys.stdout.write(
                json.dumps(
                    {
                        "schema": "vitanusa.checkpoint-list.v1",
                        "count": len(checkpoints),
                        "checkpoints": [checkpoint.checkpoint_id for checkpoint in checkpoints],
                    },
                    indent=2,
                )
                + "\n"
            )
            return EXIT_OK

        if arguments.command == "verify":
            checkpoint = find_checkpoint(arguments.checkpoint_id, store)
            drifted = verify_checkpoint(checkpoint)
            sys.stdout.write(
                json.dumps(
                    {
                        "schema": "vitanusa.verify-report.v1",
                        "checkpoint_id": checkpoint.checkpoint_id,
                        "drifted": drifted,
                        "status": "match" if not drifted else "drift",
                    },
                    indent=2,
                )
                + "\n"
            )
            return EXIT_OK if not drifted else EXIT_DRIFT

        if arguments.command == "restore":
            checkpoint = find_checkpoint(arguments.checkpoint_id, store)
            report = restore_checkpoint(
                checkpoint,
                reason=arguments.reason,
                purge_new=arguments.purge_new,
                allow_root_scope_purge=arguments.allow_root_purge,
            )
            sys.stdout.write(report.to_json())
            return EXIT_OK

        if arguments.command == "rollback":
            checkpoint = find_checkpoint(arguments.checkpoint_id, store)
            report = rollback(
                checkpoint,
                arguments.cause,
                detail=arguments.detail,
                allow_root_scope_purge=arguments.allow_root_purge,
            )
            sys.stdout.write(report.to_json())
            return EXIT_OK

        if arguments.command == "run-validation":
            checkpoint = find_checkpoint(arguments.checkpoint_id, store)
            command = [item for item in arguments.validation_command if item != "--"]
            if not command:
                raise CheckpointError("run-validation requires a command after --")
            outcome = run_guarded_validation(
                checkpoint, command, allow_root_scope_purge=arguments.allow_root_purge
            )
            sys.stdout.write(outcome.to_json())
            return EXIT_OK if outcome.status == "passed" else 1

        if arguments.command == "blocked-check":
            report = blocked_check(
                _repo_root_for(arguments),
                store,
                task_id=arguments.task,
                paths=arguments.path,
                acknowledgement=arguments.acknowledge,
            )
            sys.stdout.write(report.to_json())
            return EXIT_BLOCKED if report.has_uncontrolled_changes and report.status != "acknowledged" else EXIT_OK

    except RollbackError as error:
        sys.stderr.write(error.report.to_json())
        sys.stderr.write(
            "rollback did not complete; manual intervention is required.\n"
        )
        return EXIT_ROLLBACK_FAILED
    except CheckpointError as error:
        sys.stderr.write(f"checkpoint error: {error}\n")
        return EXIT_USAGE if "must live outside" in str(error) or "outside the repository" in str(error) else EXIT_ERROR

    parser.error(f"unknown command: {arguments.command}")
    return EXIT_USAGE  # pragma: no cover - argparse exits first


if __name__ == "__main__":
    raise SystemExit(main())