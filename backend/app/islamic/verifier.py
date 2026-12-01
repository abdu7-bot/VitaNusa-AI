"""Deterministic verification helpers for Quranic verse integrity and atomicity."""

from __future__ import annotations

import hashlib
import hmac
import re
import unicodedata
from collections.abc import Iterable
from pathlib import Path

MIN_SURAH_NUMBER = 1
MAX_SURAH_NUMBER = 114
MAX_AYAH_NUMBER = 286

FORBIDDEN_CONTROL_CODEPOINTS: frozenset[int] = frozenset(
    {
        0x0000,
        0x200B,
        0x200C,
        0x200D,
        0x2060,
        0xFEFF,
        *range(0x202A, 0x202F),
        *range(0x2066, 0x206A),
    }
)

VERSE_END_ORNAMENT = "\u06dd"
ARABIC_SCRIPT_PATTERN = re.compile(r"[\u0600-\u06FF]")
SHA256_HEX_PATTERN = re.compile(r"^[0-9a-f]{64}$")
MERGED_REFERENCE_PATTERN = re.compile(
    r"\b\d{1,3}\s*:\s*\d{1,3}\s*(?:[-,\u2013\u2014]|\b(?:sampai|hingga|dan)\b)\s*\d{1,3}\b",
    re.IGNORECASE,
)


class IslamicVerificationError(ValueError):
    """Base error raised when Islamic corpus verification fails."""


class VerseIntegrityError(IslamicVerificationError):
    """Raised when verse text fails normalization, script, or SHA-256 checks."""


class VerseAtomicityError(IslamicVerificationError):
    """Raised when verse boundaries, keys, or references violate single-verse atomicity."""


def validate_verse_key(surah_number: int, ayah_number: int) -> tuple[int, int]:
    """Validate that (surah_number, ayah_number) is a valid integer key within bounds."""

    if isinstance(surah_number, bool) or not isinstance(surah_number, int):
        raise VerseAtomicityError("surah_number must be an integer")
    if isinstance(ayah_number, bool) or not isinstance(ayah_number, int):
        raise VerseAtomicityError("ayah_number must be an integer")
    if not MIN_SURAH_NUMBER <= surah_number <= MAX_SURAH_NUMBER:
        raise VerseAtomicityError(
            f"surah_number must be between {MIN_SURAH_NUMBER} and {MAX_SURAH_NUMBER}"
        )
    if not 1 <= ayah_number <= MAX_AYAH_NUMBER:
        raise VerseAtomicityError(
            f"ayah_number must be between 1 and {MAX_AYAH_NUMBER}"
        )
    return surah_number, ayah_number


def normalize_arabic_nfc(text: str) -> str:
    """Reject forbidden control characters and normalize Arabic text with NFC."""

    if not isinstance(text, str):
        raise VerseIntegrityError("verse text must be a string")

    for ch in text:
        code_point = ord(ch)
        if code_point in FORBIDDEN_CONTROL_CODEPOINTS:
            raise VerseIntegrityError(
                f"forbidden control code point U+{code_point:04X} in verse text"
            )

    normalized = unicodedata.normalize("NFC", text).strip()
    if not normalized:
        raise VerseIntegrityError("verse text must not be empty")
    return normalized


def _is_verse_number_char(ch: str) -> bool:
    return (
        ch.isspace()
        or ("0" <= ch <= "9")
        or ("\u0660" <= ch <= "\u0669")
        or ("\u06f0" <= ch <= "\u06f9")
    )


def verify_atomic_verse_text(
    surah_number: int,
    ayah_number: int,
    text_uthmani: str,
) -> str:
    """Verify that verse text is valid NFC Arabic script representing a single ayah."""

    validate_verse_key(surah_number, ayah_number)
    normalized = normalize_arabic_nfc(text_uthmani)

    if not ARABIC_SCRIPT_PATTERN.search(normalized):
        raise VerseIntegrityError("verse text must contain Arabic script characters")

    if "\n" in normalized or "\r" in normalized:
        raise VerseAtomicityError(
            "atomic verse text must not contain multiple lines"
        )

    ornament_count = normalized.count(VERSE_END_ORNAMENT)
    if ornament_count > 1:
        raise VerseAtomicityError(
            "atomic verse text must not contain multiple verse-end ornaments"
        )
    if ornament_count == 1:
        _, trailing = normalized.split(VERSE_END_ORNAMENT, 1)
        if any(not _is_verse_number_char(ch) for ch in trailing):
            raise VerseAtomicityError(
                "atomic verse text must not contain text after a verse-end ornament"
            )

    return normalized


def compute_verse_sha256(
    surah_number: int,
    ayah_number: int,
    text_uthmani: str,
) -> str:
    """Compute canonical SHA-256 bound to (surah_number, ayah_number, text_uthmani)."""

    surah, ayah = validate_verse_key(surah_number, ayah_number)
    normalized = verify_atomic_verse_text(surah, ayah, text_uthmani)
    payload = f"{surah}:{ayah}:{normalized}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def verify_verse_integrity(
    surah_number: int,
    ayah_number: int,
    text_uthmani: str,
    expected_sha256: str,
) -> str:
    """Verify verse atomicity and SHA-256 digest, returning normalized text."""

    if not isinstance(expected_sha256, str) or not SHA256_HEX_PATTERN.fullmatch(
        expected_sha256
    ):
        raise VerseIntegrityError("expected_sha256 must be a 64-character lowercase hex digest")

    surah, ayah = validate_verse_key(surah_number, ayah_number)
    normalized = verify_atomic_verse_text(surah, ayah, text_uthmani)
    actual_sha256 = hashlib.sha256(
        f"{surah}:{ayah}:{normalized}".encode("utf-8")
    ).hexdigest()
    if not hmac.compare_digest(actual_sha256, expected_sha256):
        raise VerseIntegrityError(
            f"verse SHA-256 mismatch for {surah}:{ayah}"
        )
    return normalized


def assert_single_verse_reference(reference_label: str) -> None:
    """Reject merged or ranged verse references such as '2:168-172' or '2:168,172'."""

    if not isinstance(reference_label, str) or not reference_label.strip():
        raise VerseAtomicityError("reference_label must be a non-empty string")
    if MERGED_REFERENCE_PATTERN.search(reference_label):
        raise VerseAtomicityError(
            f"merged or ranged verse reference is forbidden: {reference_label!r}"
        )


def reject_duplicate_verse_keys(
    keys: Iterable[tuple[int, int]],
) -> tuple[tuple[int, int], ...]:
    """Validate each (surah, ayah) key and reject duplicate entries."""

    validated: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    for item in keys:
        if not isinstance(item, tuple) or len(item) != 2:
            raise VerseAtomicityError("each verse key must be a (surah, ayah) tuple")
        key = validate_verse_key(item[0], item[1])
        if key in seen:
            raise VerseAtomicityError(f"duplicate verse key in request: {key[0]}:{key[1]}")
        seen.add(key)
        validated.append(key)
    return tuple(validated)


def compute_file_sha256(path: Path) -> str:
    """Stream a file in 64 KiB chunks and return its lowercase hex SHA-256 digest."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
