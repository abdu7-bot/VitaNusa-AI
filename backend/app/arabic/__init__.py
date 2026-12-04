"""VitaNusa Arabic Verification Engine package (P5: T050+)."""

from .exact_verifier import (
    ExactArabicVerificationResult,
    VALID_MATCH_LEVELS,
    verify_against_quran_corpus,
    verify_exact_arabic_text,
)
from .normalizer import (
    ARABIC_DIACRITICS_RE,
    TATWEEL,
    ArabicNormalizationResult,
    normalize_arabic_script,
)

__all__ = [
    "ARABIC_DIACRITICS_RE",
    "ArabicNormalizationResult",
    "ExactArabicVerificationResult",
    "TATWEEL",
    "VALID_MATCH_LEVELS",
    "normalize_arabic_script",
    "verify_against_quran_corpus",
    "verify_exact_arabic_text",
]
