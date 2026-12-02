"""Content & source license verification gate for the Islamic SQLite corpus (IS011)."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from .verifier import compute_verse_sha256, IslamicVerificationError

ALLOWED_SOURCE_LICENSES: frozenset[str] = frozenset(
    {
        "Tanzil Verbatim License (CC-BY-ND 3.0)",
        "Verbatim",
        "Attribution",
        "GNU GPL + Verbatim Terms",
        "GNU GPL",
        "Public Domain / Attribution",
        "Public Domain",
        "CC0 1.0",
        "CC-BY 4.0",
        "CC-BY-SA 4.0",
        "MIT",
        "Apache-2.0",
    }
)

_AUTOMATED_REVIEWER_SUBSTRINGS = (
    "pipeline",
    "render-build",
    "github-actions",
    "actions-user",
    "automated",
    "builder",
    "workflow",
    "dependabot",
    "renovate",
    "noreply",
    "localhost",
)
_AUTOMATED_REVIEWER_WORD_RE = re.compile(
    r"(?:^|[^a-z0-9])(?:bot|ci|cd|auto|cron|script|runner|system|agent|llm|ai)(?:$|[^a-z0-9])",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ContentAuditReport:
    """Verified content & license summary returned by audit_content_and_licenses."""

    license_audit: str
    active_sources: int
    verified_verses: int
    approved_hadiths: int
    approved_tafsir: int
    approved_scholarly_positions: int
    strict_human_reviewer: bool

    def to_health_dict(self) -> dict[str, object]:
        return {
            "licenseAudit": self.license_audit,
            "activeSources": self.active_sources,
            "verifiedVerses": self.verified_verses,
            "approvedHadiths": self.approved_hadiths,
            "approvedTafsir": self.approved_tafsir,
            "approvedScholarlyPositions": self.approved_scholarly_positions,
            "strictHumanReviewer": self.strict_human_reviewer,
        }


def validate_human_reviewer_identity(
    reviewer: object,
    *,
    strict: bool = True,
    context: str = "corpus record",
) -> str:
    """Validate that approved/curated records carry a non-bot, non-pipeline human reviewer."""

    from .corpus import CorpusIntegrityError

    if not isinstance(reviewer, str) or not reviewer.strip():
        raise CorpusIntegrityError(f"{context} missing non-empty reviewer identity")
    value = reviewer.strip()
    lowered = value.lower()
    if not strict and lowered in {"unreviewed-local-build", "reviewer-test"}:
        return value
    if any(tok in lowered for tok in _AUTOMATED_REVIEWER_SUBSTRINGS) or _AUTOMATED_REVIEWER_WORD_RE.search(
        lowered
    ):
        raise CorpusIntegrityError(
            f"{context} has automated or bot reviewer identity: {value!r}"
        )
    return value


def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _is_valid_source_url(url: object) -> bool:
    return isinstance(url, str) and (
        url.startswith("https://") or url.startswith("http://")
    )


def verify_corpus_content_and_licenses(
    conn: sqlite3.Connection,
    *,
    strict_human_reviewer: bool = True,
) -> ContentAuditReport:
    """Fail closed if any active source or approved content violates license, provenance, or grade rules."""

    from .corpus import CorpusIntegrityError

    try:
        source_rows = conn.execute(
            """
            SELECT source_id, category, license, source_url, sha256, verified_by, status
            FROM sources_manifest
            WHERE status = 'active'
            """
        ).fetchall()
    except sqlite3.Error as exc:
        raise CorpusIntegrityError("failed to audit sources_manifest") from exc

    if not source_rows:
        raise CorpusIntegrityError("sources_manifest has zero active sources")

    active_sources: dict[str, dict[str, str]] = {}
    for row in source_rows:
        source_id = str(row["source_id"])
        license_name = str(row["license"] or "").strip()
        source_url = str(row["source_url"] or "").strip()
        sha256 = str(row["sha256"] or "").strip().lower()
        verified_by = validate_human_reviewer_identity(
            row["verified_by"],
            strict=strict_human_reviewer,
            context=f"sources_manifest[{source_id}]",
        )
        if license_name not in ALLOWED_SOURCE_LICENSES:
            raise CorpusIntegrityError(
                f"unapproved source license {license_name!r} for active source {source_id!r}"
            )
        if not _is_valid_source_url(source_url):
            raise CorpusIntegrityError(f"invalid source_url for active source {source_id!r}")
        if not sha256:
            raise CorpusIntegrityError(f"invalid sha256 digest for active source {source_id!r}")
        active_sources[source_id] = {
            "license": license_name,
            "verified_by": verified_by,
        }

    # Verify Quranic verses exist and sample hashes are intact.
    verse_count_row = conn.execute("SELECT COUNT(*) FROM quran_verses").fetchone()
    verse_count = int(verse_count_row[0]) if verse_count_row else 0
    if verse_count <= 0:
        raise CorpusIntegrityError("quran_verses table is empty")

    sample_verses = conn.execute(
        """
        SELECT q.surah_number, q.ayah_number, q.text_uthmani, q.source_id, q.verse_sha256
        FROM quran_verses AS q
        WHERE q.rowid IN (
            (SELECT MIN(rowid) FROM quran_verses),
            (SELECT MAX(rowid) FROM quran_verses)
        )
           OR (q.surah_number = 1 AND q.ayah_number = 1)
           OR (q.surah_number = 2 AND q.ayah_number = 168)
        """
    ).fetchall()
    for vrow in sample_verses:
        src_id = str(vrow["source_id"])
        if src_id not in active_sources:
            raise CorpusIntegrityError(f"quran_verse references non-active source {src_id!r}")
        try:
            computed = compute_verse_sha256(
                int(vrow["surah_number"]),
                int(vrow["ayah_number"]),
                str(vrow["text_uthmani"]),
            )
        except IslamicVerificationError as exc:
            raise CorpusIntegrityError("sample verse integrity verification failed") from exc
        if computed != str(vrow["verse_sha256"]):
            raise CorpusIntegrityError("sample verse SHA-256 mismatch in quran_verses")

    # Audit approved hadiths: valid grade, allowlisted active source, human reviewer.
    approved_hadiths = 0
    if _table_exists(conn, "hadiths"):
        row_cnt = conn.execute(
            "SELECT COUNT(*) FROM hadiths WHERE review_status = 'approved'"
        ).fetchone()
        approved_hadiths = int(row_cnt[0]) if row_cnt else 0

        bad_hadith_grade = conn.execute(
            """
            SELECT hadith_id, grade FROM hadiths
            WHERE review_status = 'approved'
              AND grade NOT IN ('shahih', 'hasan')
            LIMIT 1
            """
        ).fetchone()
        if bad_hadith_grade is not None:
            raise CorpusIntegrityError(
                f"approved hadith {bad_hadith_grade['hadith_id']!r} has disallowed grade {bad_hadith_grade['grade']!r}"
            )

        bad_hadith_source = conn.execute(
            """
            SELECT h.hadith_id, h.source_id
            FROM hadiths AS h
            LEFT JOIN sources_manifest AS sm ON sm.source_id = h.source_id
            WHERE h.review_status = 'approved'
              AND (sm.source_id IS NULL OR sm.status != 'active' OR sm.license NOT IN ({licenses}))
            LIMIT 1
            """.format(licenses=",".join("?" for _ in ALLOWED_SOURCE_LICENSES)),
            tuple(sorted(ALLOWED_SOURCE_LICENSES)),
        ).fetchone()
        if bad_hadith_source is not None:
            raise CorpusIntegrityError(
                f"approved hadith {bad_hadith_source['hadith_id']!r} references unlicensed or inactive source {bad_hadith_source['source_id']!r}"
            )

        hadith_reviewers = conn.execute(
            "SELECT DISTINCT verified_by FROM hadiths WHERE review_status = 'approved'"
        ).fetchall()
        for rrow in hadith_reviewers:
            validate_human_reviewer_identity(
                rrow["verified_by"],
                strict=strict_human_reviewer,
                context="approved hadith",
            )

    # Audit approved tafsir_entries: fail closed on any unlicensed/unreviewed entry.
    approved_tafsir = 0
    if _table_exists(conn, "tafsir_entries"):
        t_cnt = conn.execute(
            "SELECT COUNT(*) FROM tafsir_entries WHERE review_status = 'approved'"
        ).fetchone()
        approved_tafsir = int(t_cnt[0]) if t_cnt else 0
        if approved_tafsir > 0:
            tafsir_rows = conn.execute(
                """
                SELECT t.entry_id, t.book_title, t.scholar_name, t.content_text,
                       t.source_id, t.verified_by, sm.status AS src_status, sm.license AS src_license
                FROM tafsir_entries AS t
                LEFT JOIN sources_manifest AS sm ON sm.source_id = t.source_id
                WHERE t.review_status = 'approved'
                """
            ).fetchall()
            for trow in tafsir_rows:
                eid = str(trow["entry_id"])
                if trow["src_status"] != "active" or str(trow["src_license"] or "") not in ALLOWED_SOURCE_LICENSES:
                    raise CorpusIntegrityError(
                        f"approved tafsir {eid!r} lacks active allowlisted source license ({trow['src_license']!r})"
                    )
                if (
                    not str(trow["book_title"] or "").strip()
                    or not str(trow["scholar_name"] or "").strip()
                    or not str(trow["content_text"] or "").strip()
                ):
                    raise CorpusIntegrityError(
                        f"approved tafsir {eid!r} is missing mandatory scholar/book/content metadata"
                    )
                validate_human_reviewer_identity(
                    trow["verified_by"],
                    strict=strict_human_reviewer,
                    context=f"approved tafsir {eid}",
                )

    # Audit approved scholarly_positions.
    approved_positions = 0
    if _table_exists(conn, "scholarly_positions"):
        p_cnt = conn.execute(
            "SELECT COUNT(*) FROM scholarly_positions WHERE review_status = 'approved'"
        ).fetchone()
        approved_positions = int(p_cnt[0]) if p_cnt else 0
        if approved_positions > 0:
            pos_rows = conn.execute(
                """
                SELECT position_id, summary, scholar_or_madhhab, citation_ref, verified_by
                FROM scholarly_positions
                WHERE review_status = 'approved'
                """
            ).fetchall()
            for prow in pos_rows:
                pid = str(prow["position_id"])
                if (
                    not str(prow["summary"] or "").strip()
                    or not str(prow["scholar_or_madhhab"] or "").strip()
                    or not str(prow["citation_ref"] or "").strip()
                ):
                    raise CorpusIntegrityError(
                        f"approved scholarly_position {pid!r} lacks summary/scholar/citation_ref"
                    )
                validate_human_reviewer_identity(
                    prow["verified_by"],
                    strict=strict_human_reviewer,
                    context=f"approved scholarly_position {pid}",
                )

    return ContentAuditReport(
        license_audit="passed",
        active_sources=len(active_sources),
        verified_verses=verse_count,
        approved_hadiths=approved_hadiths,
        approved_tafsir=approved_tafsir,
        approved_scholarly_positions=approved_positions,
        strict_human_reviewer=strict_human_reviewer,
    )
