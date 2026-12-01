"""Read-only SQLite corpus loader with SHA-256 manifest verification (M1)."""

from __future__ import annotations

import hmac
import json
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from .verifier import (
    IslamicVerificationError,
    SHA256_HEX_PATTERN,
    compute_file_sha256,
    reject_duplicate_verse_keys,
    validate_verse_key,
    verify_verse_integrity,
)

REQUIRED_M1_TABLES: frozenset[str] = frozenset(
    {
        "sources_manifest",
        "surahs",
        "quran_verses",
        "quran_translations",
    }
)


class CorpusError(RuntimeError):
    """Base exception for verified Islamic corpus operations."""


class CorpusUnavailableError(CorpusError):
    """Raised when the corpus directory, manifest, SQLite file, or schema is unavailable."""


class CorpusIntegrityError(CorpusError):
    """Raised when manifest validation, SHA-256 verification, or verse integrity fails."""


@dataclass(frozen=True, slots=True)
class CorpusManifest:
    schema_version: str
    sqlite_filename: str
    sqlite_sha256: str
    created_at: str
    verified_by: str


@dataclass(frozen=True, slots=True)
class VerseTranslation:
    lang: str
    translator_id: str
    translation_text: str
    footnote: str | None
    source_id: str


@dataclass(frozen=True, slots=True)
class VerifiedVerse:
    surah_number: int
    ayah_number: int
    surah_name_arabic: str
    surah_name_latin: str
    surah_name_id: str
    text_uthmani: str
    text_imlaei_normalized: str
    verse_source_id: str
    verse_sha256: str
    translations: tuple[VerseTranslation, ...]


def _require_non_empty_str(raw: dict[str, object], field: str) -> str:
    value = raw.get(field)
    if not isinstance(value, str) or not value.strip():
        raise CorpusIntegrityError(
            f"manifest field {field!r} must be a non-empty string"
        )
    return value.strip()


def _validate_safe_filename(filename: str, *, label: str) -> str:
    if (
        not filename
        or "/" in filename
        or "\\" in filename
        or ".." in filename
        or Path(filename).name != filename
    ):
        raise CorpusIntegrityError(f"invalid {label}: {filename!r}")
    return filename


def load_corpus_manifest(manifest_path: Path) -> CorpusManifest:
    """Load and validate corpus manifest.json metadata."""

    if manifest_path.is_symlink():
        raise CorpusIntegrityError("corpus manifest must not be a symlink")
    if not manifest_path.exists() or not manifest_path.is_file():
        raise CorpusUnavailableError(
            f"corpus manifest not found: {manifest_path.name}"
        )

    try:
        raw_text = manifest_path.read_text(encoding="utf-8")
        raw = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CorpusUnavailableError("unable to parse corpus manifest JSON") from exc

    if not isinstance(raw, dict):
        raise CorpusUnavailableError("corpus manifest JSON must be an object")

    schema_version = _require_non_empty_str(raw, "schema_version")
    sqlite_filename = _validate_safe_filename(
        _require_non_empty_str(raw, "sqlite_filename"),
        label="sqlite_filename",
    )
    sqlite_sha256 = _require_non_empty_str(raw, "sqlite_sha256")
    if not SHA256_HEX_PATTERN.fullmatch(sqlite_sha256):
        raise CorpusIntegrityError(
            "manifest sqlite_sha256 must be a 64-character lowercase hex digest"
        )
    created_at = _require_non_empty_str(raw, "created_at")
    verified_by = _require_non_empty_str(raw, "verified_by")

    return CorpusManifest(
        schema_version=schema_version,
        sqlite_filename=sqlite_filename,
        sqlite_sha256=sqlite_sha256,
        created_at=created_at,
        verified_by=verified_by,
    )


def verify_corpus_files(
    corpus_dir: Path,
    *,
    manifest_filename: str = "manifest.json",
) -> tuple[Path, CorpusManifest]:
    """Verify corpus directory, manifest, SQLite file containment, and SHA-256."""

    safe_manifest_name = _validate_safe_filename(
        manifest_filename.strip(),
        label="manifest_filename",
    )
    if not corpus_dir.exists() or not corpus_dir.is_dir():
        raise CorpusUnavailableError("corpus directory does not exist")

    manifest = load_corpus_manifest(corpus_dir / safe_manifest_name)
    db_path = corpus_dir / manifest.sqlite_filename

    if db_path.is_symlink():
        raise CorpusIntegrityError("corpus SQLite database must not be a symlink")

    resolved_dir = corpus_dir.resolve()
    resolved_db = db_path.resolve()
    if resolved_db.parent != resolved_dir:
        raise CorpusIntegrityError(
            "corpus SQLite database resolves outside corpus directory"
        )

    if not db_path.exists() or not db_path.is_file():
        raise CorpusUnavailableError("corpus SQLite database file is missing")

    actual_sha256 = compute_file_sha256(resolved_db)
    if not hmac.compare_digest(actual_sha256, manifest.sqlite_sha256):
        raise CorpusIntegrityError("corpus SQLite SHA-256 verification failed")

    return resolved_db, manifest


def _open_readonly_sqlite(db_path: Path) -> sqlite3.Connection:
    uri = f"file:{quote(str(db_path.resolve()), safe='/')}?mode=ro"
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    except sqlite3.Error as exc:
        if conn is not None:
            conn.close()
        raise CorpusUnavailableError("failed to open read-only corpus SQLite") from exc


class IslamicCorpus:
    """Verified read-only accessor for the M1 Quranic corpus."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        manifest: CorpusManifest,
        db_path: Path,
    ) -> None:
        self._conn = conn
        self.manifest = manifest
        self.db_path = db_path

    @classmethod
    def open(
        cls,
        corpus_dir: Path | str,
        *,
        manifest_filename: str = "manifest.json",
    ) -> IslamicCorpus:
        db_path, manifest = verify_corpus_files(
            Path(corpus_dir),
            manifest_filename=manifest_filename,
        )
        conn = _open_readonly_sqlite(db_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
            present_tables = {row["name"] for row in rows}
            missing = REQUIRED_M1_TABLES.difference(present_tables)
            if missing:
                conn.close()
                raise CorpusUnavailableError(
                    f"missing required M1 corpus table(s): {', '.join(sorted(missing))}"
                )
        except sqlite3.Error as exc:
            conn.close()
            raise CorpusIntegrityError("corpus schema inspection failed") from exc

        return cls(conn=conn, manifest=manifest, db_path=db_path)

    def __enter__(self) -> IslamicCorpus:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def get_verse(
        self,
        surah_number: int,
        ayah_number: int,
        *,
        lang: str | None = "id",
    ) -> VerifiedVerse | None:
        """Fetch one verified atomic verse with strictly separated translations."""

        surah, ayah = validate_verse_key(surah_number, ayah_number)
        try:
            row = self._conn.execute(
                """
                SELECT
                    v.surah_number,
                    v.ayah_number,
                    s.name_arabic AS surah_name_arabic,
                    s.name_latin AS surah_name_latin,
                    s.name_id AS surah_name_id,
                    v.text_uthmani,
                    v.text_imlaei_normalized,
                    v.source_id AS verse_source_id,
                    v.verse_sha256,
                    sm.status AS source_status
                FROM quran_verses AS v
                JOIN surahs AS s ON s.surah_number = v.surah_number
                JOIN sources_manifest AS sm ON sm.source_id = v.source_id
                WHERE v.surah_number = ? AND v.ayah_number = ?
                """,
                (surah, ayah),
            ).fetchone()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query verified verse") from exc

        if row is None:
            return None

        if row["source_status"] != "active":
            raise CorpusIntegrityError(
                f"verse source {row['verse_source_id']!r} is not active"
            )

        try:
            verified_text = verify_verse_integrity(
                surah,
                ayah,
                row["text_uthmani"],
                row["verse_sha256"],
            )
        except IslamicVerificationError as exc:
            raise CorpusIntegrityError(str(exc)) from exc

        translations = self._fetch_translations(surah, ayah, lang=lang)
        return VerifiedVerse(
            surah_number=row["surah_number"],
            ayah_number=row["ayah_number"],
            surah_name_arabic=row["surah_name_arabic"],
            surah_name_latin=row["surah_name_latin"],
            surah_name_id=row["surah_name_id"],
            text_uthmani=verified_text,
            text_imlaei_normalized=row["text_imlaei_normalized"],
            verse_source_id=row["verse_source_id"],
            verse_sha256=row["verse_sha256"],
            translations=translations,
        )

    def _fetch_translations(
        self,
        surah_number: int,
        ayah_number: int,
        *,
        lang: str | None,
    ) -> tuple[VerseTranslation, ...]:
        base_query = """
            SELECT
                t.lang,
                t.translator_id,
                t.translation_text,
                t.footnote,
                t.source_id
            FROM quran_translations AS t
            JOIN sources_manifest AS sm ON sm.source_id = t.source_id
            WHERE t.surah_number = ?
              AND t.ayah_number = ?
              AND sm.status = 'active'
        """
        params: list[object] = [surah_number, ayah_number]
        if lang is not None:
            base_query += " AND t.lang = ?"
            params.append(lang)
        base_query += " ORDER BY t.lang ASC, t.translator_id ASC"

        try:
            rows = self._conn.execute(base_query, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query verse translations") from exc

        return tuple(
            VerseTranslation(
                lang=tr["lang"],
                translator_id=tr["translator_id"],
                translation_text=tr["translation_text"],
                footnote=tr["footnote"],
                source_id=tr["source_id"],
            )
            for tr in rows
        )

    def get_verses_distinct(
        self,
        keys: Iterable[tuple[int, int]],
        *,
        lang: str | None = "id",
    ) -> dict[tuple[int, int], VerifiedVerse | None]:
        """Fetch multiple distinct verses individually without merging texts."""

        validated_keys = reject_duplicate_verse_keys(keys)
        return {
            key: self.get_verse(key[0], key[1], lang=lang)
            for key in validated_keys
        }
