"""Exact & diacritic-insensitive Arabic text verification against canonical sources (T051)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .normalizer import normalize_arabic_script

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus

VALID_MATCH_LEVELS = frozenset(
    {
        "exact_uthmani",
        "diacritic_insensitive_match",
        "mismatch",
    }
)


@dataclass(frozen=True, slots=True)
class ExactArabicVerificationResult:
    """Comparison report between candidate Arabic text and canonical expected text."""

    match_level: str
    exact_match: bool
    normalized_match: bool
    expected_text: str
    actual_text: str
    first_diff_index: int | None
    reference_key: str
    source_id: str

    def __post_init__(self) -> None:
        if self.match_level not in VALID_MATCH_LEVELS:
            raise ValueError(f"unsupported match_level: {self.match_level!r}")


def _first_diff_index(left: str, right: str) -> int | None:
    limit = min(len(left), len(right))
    for idx in range(limit):
        if left[idx] != right[idx]:
            return idx
    if len(left) != len(right):
        return limit
    return None


def verify_exact_arabic_text(
    actual_text: str,
    expected_text: str,
    *,
    reference_key: str = "",
    source_id: str = "",
) -> ExactArabicVerificationResult:
    """Verify exact NFC match vs diacritic-insensitive skeleton match for Arabic text."""
    actual_norm = normalize_arabic_script(actual_text)
    expected_norm = normalize_arabic_script(expected_text)

    if actual_norm.nfc == expected_norm.nfc:
        return ExactArabicVerificationResult(
            match_level="exact_uthmani",
            exact_match=True,
            normalized_match=True,
            expected_text=expected_norm.nfc,
            actual_text=actual_norm.nfc,
            first_diff_index=None,
            reference_key=reference_key,
            source_id=source_id,
        )

    diff_idx = _first_diff_index(actual_norm.nfc, expected_norm.nfc)
    normalized_match = (
        bool(actual_norm.search_key)
        and actual_norm.search_key == expected_norm.search_key
    )
    match_level = "diacritic_insensitive_match" if normalized_match else "mismatch"
    return ExactArabicVerificationResult(
        match_level=match_level,
        exact_match=False,
        normalized_match=normalized_match,
        expected_text=expected_norm.nfc,
        actual_text=actual_norm.nfc,
        first_diff_index=diff_idx,
        reference_key=reference_key,
        source_id=source_id,
    )


def verify_against_quran_corpus(
    corpus: IslamicCorpus,
    surah: int,
    ayah: int,
    text: str,
) -> ExactArabicVerificationResult:
    """Verify candidate Arabic text against canonical Quranic Uthmani verse in corpus."""
    ref_key = f"{surah}:{ayah}"
    verse = corpus.get_verse(surah, ayah)
    if verse is None:
        actual_norm = normalize_arabic_script(text)
        return ExactArabicVerificationResult(
            match_level="mismatch",
            exact_match=False,
            normalized_match=False,
            expected_text="",
            actual_text=actual_norm.nfc,
            first_diff_index=0,
            reference_key=ref_key,
            source_id="",
        )
    return verify_exact_arabic_text(
        text,
        verse.text_uthmani,
        reference_key=ref_key,
        source_id=verse.verse_source_id,
    )


__all__ = [
    "ExactArabicVerificationResult",
    "VALID_MATCH_LEVELS",
    "verify_against_quran_corpus",
    "verify_exact_arabic_text",
]
