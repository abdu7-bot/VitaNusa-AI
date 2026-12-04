"""VitaNusa Arabic Verification Engine package (P5: T050+)."""

from .normalizer import (
    ARABIC_DIACRITICS_RE,
    TATWEEL,
    ArabicNormalizationResult,
    normalize_arabic_script,
)

__all__ = [
    "ARABIC_DIACRITICS_RE",
    "ArabicNormalizationResult",
    "TATWEEL",
    "normalize_arabic_script",
]
