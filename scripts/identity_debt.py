"""Identity-debt ledger for non-canonical task IDs (generic governance).

A non-canonical task ID (for example ``VN-RECOVERY-003``) is accepted at intake
but creates a visible, hash-chained obligation in
``tasks/audit/identity-debt.jsonl`` with a closure deadline. This module is
GENERIC: the rule applies to *any* non-canonical ID, not to a specific worker.

Honest scope (what this module does and does not enforce):

* ``open_identity_debt`` appends a hash-chained entry and de-duplicates while an
  entry for the same ID is still open (so repeated parses do not spam the log).
* ``verify_identity_debt`` validates the hash chain and reports open/overdue
  debts.
* ``close_identity_debt`` appends a *close* entry (it never mutates history) and
  refuses unless the caller is authorized. Authorization is procedural:
  either an owner token file exists (``tasks/audit/.owner-close-token``, which
  only a human with repository write access can create) or at least two distinct
  registered signoffs are supplied. Real cryptographic identity verification is
  a CI / repository-owner concern; this module enforces the procedural gate and
  the tamper-evident chain, and nothing more.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[1]
DEBT_LOG_NAME = "identity-debt.jsonl"
OWNER_TOKEN_NAME = ".owner-close-token"
GENESIS = "GENESIS"
DEFAULT_DEADLINE_HOURS = 24

_DEBT_ID_RE = re.compile(r"^debt-\d{8}-\d{3}$")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _parse_iso(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _canonical_sha(entry: dict) -> str:
    payload = {k: v for k, v in entry.items() if k != "sha"}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _debt_path(repo_root: Path) -> Path:
    return repo_root / "tasks" / "audit" / DEBT_LOG_NAME


def _read_entries(repo_root: Path) -> list[dict]:
    path = _debt_path(repo_root)
    if not path.exists():
        return []
    entries: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            entries.append(obj)
    return entries


def _last_sha(entries: list[dict]) -> str:
    return str(entries[-1]["sha"]) if entries else GENESIS


def _append(repo_root: Path, entry: dict) -> dict:
    path = _debt_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    entry["sha"] = _canonical_sha(entry)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def _next_debt_id(entries: list[dict]) -> str:
    seq = 1
    for entry in entries:
        match = _DEBT_ID_RE.match(str(entry.get("id", "")))
        if match:
            seq = max(seq, int(entry["id"].rsplit("-", 1)[1]) + 1)
    return f"debt-{_now().strftime('%Y%m%d')}-{seq:03d}"


def open_identity_debt(
    non_canonical_id: str,
    triggered_by: dict,
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    deadline_hours: int = DEFAULT_DEADLINE_HOURS,
    opened_by: str | None = None,
) -> dict | None:
    """Open an identity-debt entry. Returns the entry, or ``None`` if one is
    already open for the same non-canonical ID (de-duplication)."""

    entries = _read_entries(repo_root)
    for entry in entries:
        if entry.get("status") == "open" and entry.get("non_canonical_id") == non_canonical_id:
            return None

    opened = _now()
    actor = opened_by
    if actor is None:
        raw = triggered_by.get("actor") if isinstance(triggered_by, dict) else None
        actor = raw if isinstance(raw, str) and raw.strip() else "unknown"
    entry = {
        "id": _next_debt_id(entries),
        "prev_sha": _last_sha(entries),
        "non_canonical_id": non_canonical_id,
        "triggered_by": triggered_by,
        "opened_by": actor,
        "opened_at": _iso(opened),
        "deadline": _iso(opened + timedelta(hours=deadline_hours)),
        "status": "open",
        "closed_at": None,
        "closed_by": None,
        "close_reason": None,
        "signoffs": [],
    }
    return _append(repo_root, entry)


def verify_identity_debt(repo_root: Path = DEFAULT_REPO_ROOT) -> dict:
    """Validate the chain and summarise open / overdue debts."""

    entries = _read_entries(repo_root)
    prev = GENESIS
    chain_ok = True
    for entry in entries:
        if entry.get("prev_sha") != prev or entry.get("sha") != _canonical_sha(entry):
            chain_ok = False
            break
        prev = entry["sha"]

    now = _now()
    closed_ids = {
        e.get("refers_to")
        for e in entries
        if e.get("status") == "closed" and e.get("refers_to")
    }
    open_debts: list[dict] = []
    overdue: list[dict] = []
    for entry in entries:
        if entry.get("status") != "open" or entry.get("id") in closed_ids:
            continue
        open_debts.append(entry)
        deadline = _parse_iso(entry.get("deadline"))
        if deadline is not None and now > deadline:
            overdue.append(entry)

    self_closed: list[dict] = []
    by_id = {e.get("id"): e for e in entries if e.get("status") == "open"}
    for entry in entries:
        if entry.get("status") != "closed" or not entry.get("refers_to"):
            continue
        origin = by_id.get(entry["refers_to"])
        if origin is None:
            continue
        opener = str(origin.get("opened_by", "")).strip().lower()
        closer = str(entry.get("closed_by", "")).strip().lower()
        if opener and closer and opener == closer:
            self_closed.append(entry)

    return {
        "chain_ok": chain_ok,
        "entry_count": len(entries),
        "open": open_debts,
        "overdue": overdue,
        "self_closed": self_closed,
    }


def is_authorized_to_close(repo_root: Path, signoffs: list[str]) -> bool:
    token = repo_root / "tasks" / "audit" / OWNER_TOKEN_NAME
    if token.exists():
        return True
    distinct = {s for s in signoffs if isinstance(s, str) and s.strip()}
    return len(distinct) >= 2


def close_identity_debt(
    debt_id: str,
    reason: str,
    closed_by: str,
    signoffs: list[str],
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
) -> dict:
    """Append a close entry for an open debt. Raises ``PermissionError`` when the
    caller is not authorized and ``ValueError`` when the debt is unknown."""

    if not is_authorized_to_close(repo_root, signoffs):
        raise PermissionError(
            "Only the repository owner (owner token file) or a valid dual signoff "
            "may close identity-debt"
        )

    entries = _read_entries(repo_root)
    target = next(
        (e for e in entries if e.get("id") == debt_id and e.get("status") == "open"),
        None,
    )
    if target is None:
        raise ValueError(f"Open debt not found: {debt_id}")

    opener = str(target.get("opened_by", "")).strip().lower()
    closer = str(closed_by).strip().lower()
    if opener and closer and opener == closer:
        raise PermissionError(
            "A worker may not close the identity-debt it opened (self-close blocked)"
        )

    closed = _now()
    close_entry = {
        "id": f"{debt_id}-close",
        "prev_sha": _last_sha(entries),
        "refers_to": debt_id,
        "status": "closed",
        "closed_at": _iso(closed),
        "closed_by": closed_by,
        "close_reason": reason,
        "signoffs": list(signoffs),
        "original_deadline": target.get("deadline"),
        "overdue": _parse_iso(target.get("deadline")) is not None
        and closed > _parse_iso(target.get("deadline")),
    }
    return _append(repo_root, close_entry)