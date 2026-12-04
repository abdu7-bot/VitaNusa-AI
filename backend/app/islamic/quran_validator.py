"""Strict Arabic Quranic text & canonical verse validation (T041)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import re
from typing import TYPE_CHECKING
import unicodedata

from .verifier import (
    SHA256_HEX_PATTERN,
    VERSE_END_ORNAMENT,
    IslamicVerificationError,
    VerseAtomicityError,
    compute_verse_sha256,
    validate_verse_key,
    verify_atomic_verse_text,
    verify_verse_integrity,
)

if TYPE_CHECKING:
    from .corpus import IslamicCorpus

_HTML_TAG_RE = re.compile(r"<[a-zA-Z!/][^>]*>")
_LATIN_LETTER_RE = re.compile(r"[A-Za-z\u00C0-\u024F\u1E00-\u1EFF]")
_DIGIT_RE = re.compile(r"[0-9\u0660-\u0669\u06F0-\u06F9]")


@dataclass(frozen=True, slots=True)
class QuranValidationIssue:
    """Single validation finding raised while auditing Arabic Quran text."""

    code: str
    message: str
    severity: str = "error"


@dataclass(frozen=True, slots=True)
class QuranValidationReport:
    """Structured result of Arabic Quran script, integrity, and canonical checks."""

    surah_number: int
    ayah_number: int
    valid: bool
    normalized_arabic: str
    sha256: str
    issues: tuple[QuranValidationIssue, ...]
    canonical_match: bool | None = None


def is_allowed_arabic_codepoint(ch: str) -> bool:
    """Return True if char belongs to allowed Arabic Quran Unicode blocks or ASCII space."""
    if ch == " ":
        return True
    cp = ord(ch)
    return (
        (0x0600 <= cp <= 0x06FF)
        or (0x0750 <= cp <= 0x077F)
        or (0x08A0 <= cp <= 0x08FF)
        or (0xFB50 <= cp <= 0xFDFF)
        or (0xFE70 <= cp <= 0xFEFF)
    )


def ARABIC_ALLOWED_CHAR_CHECK(text: str) -> tuple[QuranValidationIssue, ...]:
    """Validate that Arabic Quran text contains pure Arabic script without Latin/HTML/digits."""
    issues: list[QuranValidationIssue] = []
    if _HTML_TAG_RE.search(text) or "<" in text or ">" in text:
        issues.append(
            QuranValidationIssue(
                code="html_markup",
                message="Quranic Arabic text must not contain HTML tags or angle brackets",
            )
        )
    if _LATIN_LETTER_RE.search(text):
        issues.append(
            QuranValidationIssue(
                code="latin_contamination",
                message="Quranic Arabic text must not contain Latin characters or transliteration",
            )
        )

    body_before_ornament = text.split(VERSE_END_ORNAMENT, 1)[0]
    if _DIGIT_RE.search(body_before_ornament):
        issues.append(
            QuranValidationIssue(
                code="disallowed_digit",
                message="Arabic verse body must not contain embedded digits outside trailing verse ornament",
            )
        )

    for ch in text:
        if not is_allowed_arabic_codepoint(ch):
            cp = ord(ch)
            # Avoid duplicating specific findings already captured above.
            if ch in "<>" or _LATIN_LETTER_RE.match(ch) or _DIGIT_RE.match(ch):
                continue
            issues.append(
                QuranValidationIssue(
                    code="disallowed_character",
                    message=f"Disallowed non-Arabic character U+{cp:04X} ({unicodedata.name(ch, 'UNKNOWN')})",
                )
            )
            break

    return tuple(issues)


def validate_arabic_quran_text(
    surah_number: int,
    ayah_number: int,
    text_arabic: str,
    *,
    expected_sha256: str | None = None,
    corpus: IslamicCorpus | None = None,
) -> QuranValidationReport:
    """Validate verse key, atomicity, pure Arabic script, SHA-256, and canonical corpus match."""
    issues: list[QuranValidationIssue] = []
    normalized = ""
    digest = ""
    canonical_match: bool | None = None

    try:
        surah, ayah = validate_verse_key(surah_number, ayah_number)
    except VerseAtomicityError as exc:
        return QuranValidationReport(
            surah_number=surah_number if isinstance(surah_number, int) and not isinstance(surah_number, bool) else 0,
            ayah_number=ayah_number if isinstance(ayah_number, int) and not isinstance(ayah_number, bool) else 0,
            valid=False,
            normalized_arabic="",
            sha256="",
            issues=(QuranValidationIssue(code="invalid_verse_key", message=str(exc)),),
            canonical_match=False if corpus is not None else None,
        )

    try:
        normalized = verify_atomic_verse_text(surah, ayah, text_arabic)
        digest = compute_verse_sha256(surah, ayah, normalized)
    except IslamicVerificationError as exc:
        code = "atomicity_violation" if isinstance(exc, VerseAtomicityError) else "verse_integrity_error"
        issues.append(QuranValidationIssue(code=code, message=str(exc)))
        if isinstance(text_arabic, str):
            raw_clean = unicodedata.normalize("NFC", text_arabic).strip()
            issues.extend(ARABIC_ALLOWED_CHAR_CHECK(raw_clean))
        return QuranValidationReport(
            surah_number=surah,
            ayah_number=ayah,
            valid=False,
            normalized_arabic=normalized,
            sha256=digest,
            issues=tuple(issues),
            canonical_match=False if corpus is not None else None,
        )

    issues.extend(ARABIC_ALLOWED_CHAR_CHECK(normalized))

    if expected_sha256 is not None:
        if not isinstance(expected_sha256, str) or not SHA256_HEX_PATTERN.fullmatch(expected_sha256):
            issues.append(
                QuranValidationIssue(
                    code="invalid_sha256",
                    message="expected_sha256 must be a 64-char lowercase hex digest",
                )
            )
        else:
            try:
                verify_verse_integrity(surah, ayah, normalized, expected_sha256)
            except IslamicVerificationError as exc:
                issues.append(QuranValidationIssue(code="sha256_mismatch", message=str(exc)))

    if corpus is not None:
        canonical = corpus.get_verse(surah, ayah)
        if canonical is None:
            canonical_match = False
            issues.append(
                QuranValidationIssue(
                    code="verse_not_found",
                    message=f"Verse {surah}:{ayah} not found in canonical corpus",
                )
            )
        else:
            canonical_nfc = unicodedata.normalize("NFC", canonical.text_uthmani).strip()
            if normalized != canonical_nfc:
                canonical_match = False
                issues.append(
                    QuranValidationIssue(
                        code="canonical_mismatch",
                        message=f"Arabic text does not match canonical Tanzil Uthmani verse {surah}:{ayah}",
                    )
                )
            else:
                canonical_match = True

    has_error = any(issue.severity == "error" for issue in issues)
    return QuranValidationReport(
        surah_number=surah,
        ayah_number=ayah,
        valid=not has_error,
        normalized_arabic=normalized,
        sha256=digest,
        issues=tuple(issues),
        canonical_match=canonical_match,
    )


def verify_exact_quran_quote(
    corpus: IslamicCorpus,
    surah_number: int,
    ayah_number: int,
    quoted_arabic: str,
) -> QuranValidationReport:
    """Verify an Arabic Quran quote strictly matches canonical corpus Uthmani text."""
    return validate_arabic_quran_text(
        surah_number,
        ayah_number,
        quoted_arabic,
        corpus=corpus,
    )


def audit_quran_verses(
    corpus: IslamicCorpus,
    verse_keys: Iterable[tuple[int, int]],
) -> tuple[QuranValidationReport, ...]:
    """Audit stored corpus verses for script purity, SHA-256 digest, and canonical integrity."""
    reports: list[QuranValidationReport] = []
    for surah_number, ayah_number in verse_keys:
        verse = corpus.get_verse(surah_number, ayah_number)
        if verse is None:
            reports.append(
                QuranValidationReport(
                    surah_number=surah_number,
                    ayah_number=ayah_number,
                    valid=False,
                    normalized_arabic="",
                    sha256="",
                    issues=(
                        QuranValidationIssue(
                            code="verse_not_found",
                            message=f"Verse {surah_number}:{ayah_number} not found in corpus",
                        ),
                    ),
                    canonical_match=False,
                )
            )
            continue
        reports.append(
            validate_arabic_quran_text(
                verse.surah_number,
                verse.ayah_number,
                verse.text_uthmani,
                expected_sha256=verse.verse_sha256,
                corpus=corpus,
            )
        )
    return tuple(reports)


__all__ = [
    "ARABIC_ALLOWED_CHAR_CHECK",
    "QuranValidationIssue",
    "QuranValidationReport",
    "audit_quran_verses",
    "is_allowed_arabic_codepoint",
    "validate_arabic_quran_text",
    "verify_exact_quran_quote",
]
