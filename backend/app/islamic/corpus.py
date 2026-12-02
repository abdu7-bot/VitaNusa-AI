"""Read-only SQLite corpus loader with SHA-256 manifest verification (M1)."""

from __future__ import annotations

import hmac
import json
import re
import sqlite3
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from .verifier import (
    FORBIDDEN_CONTROL_CODEPOINTS,
    IslamicVerificationError,
    SHA256_HEX_PATTERN,
    compute_file_sha256,
    reject_duplicate_verse_keys,
    validate_verse_key,
    verify_verse_integrity,
)

_DIACRITICS_OR_TATWEEL = re.compile(r"[\u0640\u064b-\u065f\u0670]")
_FTS_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)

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


@dataclass(frozen=True, slots=True)
class WordMorphology:
    surah_number: int
    ayah_number: int
    word_position: int
    surface_arabic: str
    lemma: str | None
    root_arabic: str | None
    pos_tag: str
    segments: tuple[dict[str, object], ...]
    syntax_role: str | None
    gloss_id: str | None
    gloss_en: str | None
    source_id: str


@dataclass(frozen=True, slots=True)
class VerifiedHadith:
    hadith_id: str
    collection: str
    book_name: str | None
    hadith_number: str
    matan_arabic: str
    sanad_summary: str | None
    translation_id: str
    grade: str
    grader_source: str
    takhrij_notes: str | None
    source_id: str


@dataclass(frozen=True, slots=True)
class VerifiedTafsirEntry:
    entry_id: str
    surah_number: int
    ayah_start: int
    ayah_end: int
    book_title: str
    scholar_name: str
    entry_type: str
    content_text: str
    lang: str
    source_id: str


@dataclass(frozen=True, slots=True)
class VerifiedScholarlyPosition:
    position_id: str
    topic_slug: str
    classification: str
    summary: str
    scholar_or_madhhab: str
    citation_ref: str


def _sanitize_fts_query(query: str) -> str:
    tokens = _FTS_TOKEN_RE.findall(query.strip())
    if not tokens:
        return ""
    return " AND ".join(f'"{tok}"' for tok in tokens[:12])


def _normalize_root_query(root_arabic: str) -> str:
    if not isinstance(root_arabic, str):
        return ""
    for ch in root_arabic:
        if ord(ch) in FORBIDDEN_CONTROL_CODEPOINTS:
            raise CorpusIntegrityError("forbidden control character in root query")
    normalized = unicodedata.normalize("NFC", root_arabic).strip()
    cleaned = _DIACRITICS_OR_TATWEEL.sub("", normalized)
    return "".join(ch for ch in cleaned if not ch.isspace())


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

    def _has_table(self, table_name: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
            (table_name,),
        ).fetchone()
        return row is not None

    def list_surahs(self) -> tuple[dict[str, object], ...]:
        """List metadata for surahs present in the verified corpus."""

        try:
            rows = self._conn.execute(
                """
                SELECT
                    surah_number,
                    name_arabic,
                    name_latin,
                    name_id,
                    revelation_place,
                    ayah_count
                FROM surahs
                ORDER BY surah_number ASC
                """
            ).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to list surahs") from exc
        return tuple(dict(row) for row in rows)

    def get_sources_manifest(self) -> tuple[dict[str, object], ...]:
        """Return active provenance and license entries from sources_manifest."""

        try:
            rows = self._conn.execute(
                """
                SELECT
                    source_id,
                    category,
                    title,
                    author_or_org,
                    edition_version,
                    license,
                    license_notes,
                    source_url,
                    sha256,
                    verified_by,
                    verified_at,
                    status
                FROM sources_manifest
                WHERE status = 'active'
                ORDER BY category ASC, source_id ASC
                """
            ).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query sources_manifest") from exc
        return tuple(dict(row) for row in rows)

    def _row_to_morphology(self, row: sqlite3.Row) -> WordMorphology:
        try:
            parsed = json.loads(row["morphology_json"])
            raw_segments = parsed.get("segments", []) if isinstance(parsed, dict) else []
            segments = tuple(item for item in raw_segments if isinstance(item, dict))
        except (TypeError, ValueError) as exc:
            raise CorpusIntegrityError("malformed morphology_json in corpus") from exc

        return WordMorphology(
            surah_number=row["surah_number"],
            ayah_number=row["ayah_number"],
            word_position=row["word_position"],
            surface_arabic=row["surface_arabic"],
            lemma=row["lemma"],
            root_arabic=row["root_arabic"],
            pos_tag=row["pos_tag"],
            segments=segments,
            syntax_role=row["syntax_role"],
            gloss_id=row["gloss_id"],
            gloss_en=row["gloss_en"],
            source_id=row["source_id"],
        )

    def get_verse_morphology(
        self,
        surah_number: int,
        ayah_number: int,
    ) -> tuple[WordMorphology, ...]:
        """Return word-by-word morphology, lemma, root, and syntax for one verse."""

        surah, ayah = validate_verse_key(surah_number, ayah_number)
        if not self._has_table("quran_word_morphology"):
            return ()

        try:
            rows = self._conn.execute(
                """
                SELECT
                    m.surah_number,
                    m.ayah_number,
                    m.word_position,
                    m.surface_arabic,
                    m.lemma,
                    m.root_arabic,
                    m.pos_tag,
                    m.morphology_json,
                    m.syntax_role,
                    m.gloss_id,
                    m.gloss_en,
                    m.source_id
                FROM quran_word_morphology AS m
                JOIN sources_manifest AS sm ON sm.source_id = m.source_id
                WHERE m.surah_number = ?
                  AND m.ayah_number = ?
                  AND sm.status = 'active'
                ORDER BY m.word_position ASC
                """,
                (surah, ayah),
            ).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query verse morphology") from exc
        return tuple(self._row_to_morphology(row) for row in rows)

    def find_by_root(
        self,
        root_arabic: str,
        *,
        limit: int = 50,
    ) -> tuple[WordMorphology, ...]:
        """Find Quranic word occurrences sharing an Arabic root (judhur)."""

        if not self._has_table("quran_word_morphology"):
            return ()
        normalized_root = _normalize_root_query(root_arabic)
        if not normalized_root:
            return ()
        bounded_limit = max(1, min(int(limit), 100))

        try:
            rows = self._conn.execute(
                """
                SELECT
                    m.surah_number,
                    m.ayah_number,
                    m.word_position,
                    m.surface_arabic,
                    m.lemma,
                    m.root_arabic,
                    m.pos_tag,
                    m.morphology_json,
                    m.syntax_role,
                    m.gloss_id,
                    m.gloss_en,
                    m.source_id
                FROM quran_word_morphology AS m
                JOIN sources_manifest AS sm ON sm.source_id = m.source_id
                WHERE m.root_arabic = ?
                  AND sm.status = 'active'
                ORDER BY m.surah_number ASC, m.ayah_number ASC, m.word_position ASC
                LIMIT ?
                """,
                (normalized_root, bounded_limit),
            ).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query morphology by root") from exc
        return tuple(self._row_to_morphology(row) for row in rows)

    def search_translations(
        self,
        query: str,
        *,
        lang: str = "id",
        limit: int = 20,
    ) -> tuple[VerifiedVerse, ...]:
        """Search verified translations and return SHA-256 verified verses."""

        fts_query = _sanitize_fts_query(query)
        if not fts_query:
            return ()
        bounded_limit = max(1, min(int(limit), 50))

        try:
            if self._has_table("quran_translations_fts"):
                rows = self._conn.execute(
                    """
                    SELECT DISTINCT surah_number, ayah_number
                    FROM quran_translations_fts
                    WHERE lang = ? AND quran_translations_fts MATCH ?
                    ORDER BY rank ASC, surah_number ASC, ayah_number ASC
                    LIMIT ?
                    """,
                    (lang, fts_query, bounded_limit),
                ).fetchall()
            else:
                tokens = _FTS_TOKEN_RE.findall(query.strip())[:12]
                like_clauses = " AND ".join(
                    "lower(t.translation_text) LIKE lower(?)" for _ in tokens
                )
                params: list[object] = [lang, *(f"%{tok}%" for tok in tokens), bounded_limit]
                rows = self._conn.execute(
                    f"""
                    SELECT DISTINCT t.surah_number, t.ayah_number
                    FROM quran_translations AS t
                    JOIN sources_manifest AS sm ON sm.source_id = t.source_id
                    WHERE t.lang = ?
                      AND sm.status = 'active'
                      AND {like_clauses}
                    ORDER BY t.surah_number ASC, t.ayah_number ASC
                    LIMIT ?
                    """,
                    tuple(params),
                ).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to search translations") from exc

        results: list[VerifiedVerse] = []
        for row in rows:
            verse = self.get_verse(row["surah_number"], row["ayah_number"], lang=lang)
            if verse is not None:
                results.append(verse)
        return tuple(results)

    def _row_to_hadith(self, row: sqlite3.Row) -> VerifiedHadith:
        return VerifiedHadith(
            hadith_id=row["hadith_id"],
            collection=row["collection"],
            book_name=row["book_name"],
            hadith_number=row["hadith_number"],
            matan_arabic=row["matan_arabic"],
            sanad_summary=row["sanad_summary"],
            translation_id=row["translation_id"],
            grade=row["grade"],
            grader_source=row["grader_source"],
            takhrij_notes=row["takhrij_notes"],
            source_id=row["source_id"],
        )

    def get_hadith(
        self,
        collection: str,
        hadith_number: str,
    ) -> VerifiedHadith | None:
        """Fetch one verified approved shahih/hasan hadith by collection and number."""

        if not self._has_table("hadiths"):
            return None
        col = collection.strip().lower()
        num = str(hadith_number).strip()
        if not col or not num:
            return None

        try:
            row = self._conn.execute(
                """
                SELECT
                    h.hadith_id,
                    h.collection,
                    h.book_name,
                    h.hadith_number,
                    h.matan_arabic,
                    h.sanad_summary,
                    h.translation_id,
                    h.grade,
                    h.grader_source,
                    h.takhrij_notes,
                    h.source_id
                FROM hadiths AS h
                JOIN sources_manifest AS sm ON sm.source_id = h.source_id
                WHERE lower(h.collection) = ?
                  AND h.hadith_number = ?
                  AND h.grade IN ('shahih', 'hasan')
                  AND h.review_status = 'approved'
                  AND sm.status = 'active'
                """,
                (col, num),
            ).fetchone()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query verified hadith") from exc
        return self._row_to_hadith(row) if row is not None else None

    def get_hadiths_by_number(
        self,
        hadith_number: str,
        *,
        collection: str | None = None,
        limit: int = 12,
    ) -> tuple[VerifiedHadith, ...]:
        """Return approved shahih/hasan hadiths matching hadith_number across Kutubus Sittah."""

        if not self._has_table("hadiths"):
            return ()
        num = hadith_number.strip() if isinstance(hadith_number, str) else ""
        if not num:
            return ()
        bounded_limit = max(1, min(int(limit), 50))
        col_filter = (
            collection.strip().lower()
            if isinstance(collection, str) and collection.strip()
            else None
        )

        sql = """
            SELECT
                h.hadith_id,
                h.collection,
                h.book_name,
                h.hadith_number,
                h.matan_arabic,
                h.sanad_summary,
                h.translation_id,
                h.grade,
                h.grader_source,
                h.takhrij_notes,
                h.source_id
            FROM hadiths AS h
            JOIN sources_manifest AS sm ON sm.source_id = h.source_id
            WHERE h.hadith_number = ?
              AND h.grade IN ('shahih', 'hasan')
              AND h.review_status = 'approved'
              AND sm.status = 'active'
        """
        params: list[object] = [num]
        if col_filter is not None:
            sql += " AND lower(h.collection) = ?"
            params.append(col_filter)
        sql += (
            " ORDER BY CASE lower(h.collection)"
            " WHEN 'bukhari' THEN 1"
            " WHEN 'muslim' THEN 2"
            " WHEN 'abudawud' THEN 3"
            " WHEN 'tirmidhi' THEN 4"
            " WHEN 'nasai' THEN 5"
            " WHEN 'ibnmajah' THEN 6"
            " ELSE 99 END ASC, h.hadith_id ASC LIMIT ?"
        )
        params.append(bounded_limit)
        try:
            rows = self._conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query hadiths by number") from exc
        return tuple(self._row_to_hadith(row) for row in rows)

    def search_hadiths(
        self,
        query: str,
        *,
        collection: str | None = None,
        limit: int = 10,
    ) -> tuple[VerifiedHadith, ...]:
        """Search approved shahih/hasan hadiths by Indonesian translation text."""

        if not self._has_table("hadiths"):
            return ()
        fts_query = _sanitize_fts_query(query)
        if not fts_query:
            return ()
        bounded_limit = max(1, min(int(limit), 50))
        col_filter = collection.strip().lower() if isinstance(collection, str) and collection.strip() else None

        try:
            if self._has_table("hadiths_fts"):
                sql = """
                    SELECT
                        h.hadith_id,
                        h.collection,
                        h.book_name,
                        h.hadith_number,
                        h.matan_arabic,
                        h.sanad_summary,
                        h.translation_id,
                        h.grade,
                        h.grader_source,
                        h.takhrij_notes,
                        h.source_id
                    FROM hadiths_fts AS f
                    JOIN hadiths AS h ON h.hadith_id = f.hadith_id
                    JOIN sources_manifest AS sm ON sm.source_id = h.source_id
                    WHERE hadiths_fts MATCH ?
                      AND h.grade IN ('shahih', 'hasan')
                      AND h.review_status = 'approved'
                      AND sm.status = 'active'
                """
                params: list[object] = [fts_query]
                if col_filter is not None:
                    sql += " AND lower(h.collection) = ?"
                    params.append(col_filter)
                sql += (
                    " ORDER BY f.rank ASC, h.collection ASC,"
                    " CAST(h.hadith_number AS INTEGER) ASC, h.hadith_number ASC LIMIT ?"
                )
                params.append(bounded_limit)
                rows = self._conn.execute(sql, tuple(params)).fetchall()
            else:
                tokens = _FTS_TOKEN_RE.findall(query.strip())[:12]
                like_clauses = " AND ".join(
                    "lower(h.translation_id) LIKE lower(?)" for _ in tokens
                )
                sql = f"""
                    SELECT
                        h.hadith_id,
                        h.collection,
                        h.book_name,
                        h.hadith_number,
                        h.matan_arabic,
                        h.sanad_summary,
                        h.translation_id,
                        h.grade,
                        h.grader_source,
                        h.takhrij_notes,
                        h.source_id
                    FROM hadiths AS h
                    JOIN sources_manifest AS sm ON sm.source_id = h.source_id
                    WHERE h.grade IN ('shahih', 'hasan')
                      AND h.review_status = 'approved'
                      AND sm.status = 'active'
                      AND {like_clauses}
                """
                params = [f"%{tok}%" for tok in tokens]
                if col_filter is not None:
                    sql += " AND lower(h.collection) = ?"
                    params.append(col_filter)
                sql += (
                    " ORDER BY h.collection ASC, CAST(h.hadith_number AS INTEGER) ASC,"
                    " h.hadith_number ASC LIMIT ?"
                )
                params.append(bounded_limit)
                rows = self._conn.execute(sql, tuple(params)).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to search verified hadiths") from exc
        return tuple(self._row_to_hadith(row) for row in rows)

    def get_tafsir(
        self,
        surah_number: int,
        ayah_number: int,
    ) -> tuple[VerifiedTafsirEntry, ...]:
        """Return approved tafsir / asbabun nuzul entries covering one verse."""

        surah, ayah = validate_verse_key(surah_number, ayah_number)
        if not self._has_table("tafsir_entries"):
            return ()

        try:
            rows = self._conn.execute(
                """
                SELECT
                    t.entry_id,
                    t.surah_number,
                    t.ayah_start,
                    t.ayah_end,
                    t.book_title,
                    t.scholar_name,
                    t.entry_type,
                    t.content_text,
                    t.lang,
                    t.source_id
                FROM tafsir_entries AS t
                JOIN sources_manifest AS sm ON sm.source_id = t.source_id
                WHERE t.surah_number = ?
                  AND t.ayah_start <= ?
                  AND t.ayah_end >= ?
                  AND t.review_status = 'approved'
                  AND sm.status = 'active'
                ORDER BY t.entry_type ASC, t.entry_id ASC
                """,
                (surah, ayah, ayah),
            ).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query tafsir entries") from exc

        return tuple(
            VerifiedTafsirEntry(
                entry_id=row["entry_id"],
                surah_number=row["surah_number"],
                ayah_start=row["ayah_start"],
                ayah_end=row["ayah_end"],
                book_title=row["book_title"],
                scholar_name=row["scholar_name"],
                entry_type=row["entry_type"],
                content_text=row["content_text"],
                lang=row["lang"],
                source_id=row["source_id"],
            )
            for row in rows
        )

    def get_scholarly_positions(
        self,
        topic_slug: str,
    ) -> tuple[VerifiedScholarlyPosition, ...]:
        """Return approved scholarly positions (preserving ijma' vs ikhtilaf separation)."""

        if not self._has_table("scholarly_positions"):
            return ()
        slug = topic_slug.strip().lower()
        if not slug:
            return ()

        try:
            rows = self._conn.execute(
                """
                SELECT
                    position_id,
                    topic_slug,
                    classification,
                    summary,
                    scholar_or_madhhab,
                    citation_ref
                FROM scholarly_positions
                WHERE lower(topic_slug) = ?
                  AND review_status = 'approved'
                ORDER BY position_id ASC
                """,
                (slug,),
            ).fetchall()
        except sqlite3.Error as exc:
            raise CorpusIntegrityError("failed to query scholarly positions") from exc

        return tuple(
            VerifiedScholarlyPosition(
                position_id=row["position_id"],
                topic_slug=row["topic_slug"],
                classification=row["classification"],
                summary=row["summary"],
                scholar_or_madhhab=row["scholar_or_madhhab"],
                citation_ref=row["citation_ref"],
            )
            for row in rows
        )

    def audit_content_and_licenses(
        self,
        *,
        strict_human_reviewer: bool = True,
    ):
        """Audit source licenses, human reviewer attribution, and approved content integrity."""

        from .policy_gate import verify_corpus_content_and_licenses

        return verify_corpus_content_and_licenses(
            self._conn,
            strict_human_reviewer=strict_human_reviewer,
        )
