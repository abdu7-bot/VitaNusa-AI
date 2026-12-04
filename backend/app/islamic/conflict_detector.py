"""Cross-source conflict detection for Quran verses, hadiths, and scholarly claims (T046)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
import re
import unicodedata

from .corpus import VerifiedHadith, VerifiedScholarlyPosition, VerifiedVerse
from .scholarly_taxonomy import ScholarlyClaim, normalize_epistemic_level

VALID_CONFLICT_TYPES = frozenset(
    {
        "text_mismatch",
        "grade_conflict",
        "epistemic_conflict",
        "ruling_divergence",
    }
)
VALID_CONFLICT_SEVERITIES = frozenset({"blocking", "warning", "informational"})


@dataclass(frozen=True, slots=True)
class SourceConflict:
    """Single detected contradiction or divergence across verified or candidate sources."""

    conflict_type: str
    severity: str
    entity_key: str
    description: str
    involved_sources: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.conflict_type not in VALID_CONFLICT_TYPES:
            raise ValueError(f"unsupported conflict_type: {self.conflict_type!r}")
        if self.severity not in VALID_CONFLICT_SEVERITIES:
            raise ValueError(f"unsupported conflict severity: {self.severity!r}")
        if not self.entity_key or not str(self.entity_key).strip():
            raise ValueError("entity_key must not be empty")
        if not self.description or not str(self.description).strip():
            raise ValueError("description must not be empty")


@dataclass(frozen=True, slots=True)
class ConflictReport:
    """Aggregated conflict analysis result with blocking status indicator."""

    conflicts: tuple[SourceConflict, ...]
    has_blocking_conflicts: bool
    checked_items: int


def _norm_space_nfc(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).strip())


def detect_verse_conflicts(verses: Sequence[VerifiedVerse]) -> tuple[SourceConflict, ...]:
    """Detect Arabic text or SHA-256 discrepancies across records claiming the same ayah."""
    grouped: dict[tuple[int, int], list[VerifiedVerse]] = defaultdict(list)
    for verse in verses:
        grouped[(verse.surah_number, verse.ayah_number)].append(verse)

    conflicts: list[SourceConflict] = []
    for (surah, ayah), items in sorted(grouped.items()):
        if len(items) < 2:
            continue
        texts = {_norm_space_nfc(v.text_uthmani) for v in items}
        digests = {v.verse_sha256.strip().lower() for v in items}
        if len(texts) > 1 or len(digests) > 1:
            sources = tuple(dict.fromkeys(v.verse_source_id for v in items))
            conflicts.append(
                SourceConflict(
                    conflict_type="text_mismatch",
                    severity="blocking",
                    entity_key=f"{surah}:{ayah}",
                    description=(
                        f"Conflicting Arabic text or SHA-256 detected for verse {surah}:{ayah}"
                    ),
                    involved_sources=sources,
                )
            )
    return tuple(conflicts)


def detect_hadith_conflicts(hadiths: Sequence[VerifiedHadith]) -> tuple[SourceConflict, ...]:
    """Detect matan mismatches or grading conflicts across hadith records."""
    grouped: dict[tuple[str, str], list[VerifiedHadith]] = defaultdict(list)
    for item in hadiths:
        grouped[(item.collection.strip().lower(), item.hadith_number.strip())].append(item)

    conflicts: list[SourceConflict] = []
    for (collection, num), items in sorted(grouped.items()):
        if len(items) < 2:
            continue
        key = f"{collection}:{num}"
        matans = {_norm_space_nfc(h.matan_arabic) for h in items}
        sources = tuple(dict.fromkeys(f"{h.source_id} ({h.grader_source})" for h in items))
        if len(matans) > 1:
            conflicts.append(
                SourceConflict(
                    conflict_type="text_mismatch",
                    severity="blocking",
                    entity_key=key,
                    description=f"Conflicting Arabic matan detected across records for hadith {key}",
                    involved_sources=sources,
                )
            )

        grades = {h.grade.strip().lower() for h in items}
        if len(grades) > 1:
            is_extreme = "maudhu" in grades and bool(grades & {"shahih", "hasan"})
            severity = "blocking" if is_extreme else "warning"
            conflicts.append(
                SourceConflict(
                    conflict_type="grade_conflict",
                    severity=severity,
                    entity_key=key,
                    description=(
                        f"Divergent authenticity grades for hadith {key}: {', '.join(sorted(grades))}"
                    ),
                    involved_sources=sources,
                )
            )
    return tuple(conflicts)


def detect_scholarly_conflicts(
    positions: Sequence[VerifiedScholarlyPosition | ScholarlyClaim],
) -> tuple[SourceConflict, ...]:
    """Detect epistemic contradictions (ijma' vs ikhtilaf) or divergent rulings per topic."""
    grouped: dict[str, list[tuple[str, str, str, str]]] = defaultdict(list)
    for pos in positions:
        slug = pos.topic_slug.strip().lower()
        raw_level = pos.epistemic_level if isinstance(pos, ScholarlyClaim) else pos.classification
        level = normalize_epistemic_level(raw_level)
        grouped[slug].append(
            (
                level,
                _norm_space_nfc(pos.summary).lower(),
                pos.scholar_or_madhhab.strip(),
                pos.citation_ref.strip(),
            )
        )

    conflicts: list[SourceConflict] = []
    for slug, items in sorted(grouped.items()):
        if len(items) < 2:
            continue
        levels = {item[0] for item in items}
        summaries = {item[1] for item in items}
        sources = tuple(dict.fromkeys(f"{item[2]} [{item[3]}]" for item in items))
        if "ijma" in levels and (len(levels) > 1 or len(summaries) > 1):
            conflicts.append(
                SourceConflict(
                    conflict_type="epistemic_conflict",
                    severity="blocking",
                    entity_key=slug,
                    description=(
                        f"Contradiction between claimed ijma' and non-consensus/divergent claims on topic {slug!r}"
                    ),
                    involved_sources=sources,
                )
            )
        elif len(summaries) > 1 or len({item[2].lower() for item in items}) > 1:
            conflicts.append(
                SourceConflict(
                    conflict_type="ruling_divergence",
                    severity="informational",
                    entity_key=slug,
                    description=f"Multiple distinct scholarly views recorded on topic {slug!r}",
                    involved_sources=sources,
                )
            )
    return tuple(conflicts)


def run_conflict_detection(
    *,
    verses: Sequence[VerifiedVerse] = (),
    hadiths: Sequence[VerifiedHadith] = (),
    positions: Sequence[VerifiedScholarlyPosition | ScholarlyClaim] = (),
) -> ConflictReport:
    """Run unified cross-source conflict detection over verses, hadiths, and scholarly views."""
    all_conflicts = (
        *detect_verse_conflicts(verses),
        *detect_hadith_conflicts(hadiths),
        *detect_scholarly_conflicts(positions),
    )
    has_blocking = any(c.severity == "blocking" for c in all_conflicts)
    checked = len(verses) + len(hadiths) + len(positions)
    return ConflictReport(
        conflicts=all_conflicts,
        has_blocking_conflicts=has_blocking,
        checked_items=checked,
    )


__all__ = [
    "ConflictReport",
    "SourceConflict",
    "VALID_CONFLICT_SEVERITIES",
    "VALID_CONFLICT_TYPES",
    "detect_hadith_conflicts",
    "detect_scholarly_conflicts",
    "detect_verse_conflicts",
    "run_conflict_detection",
]
