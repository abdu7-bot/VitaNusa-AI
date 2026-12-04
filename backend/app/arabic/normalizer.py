"""Arabic Unicode & script normalization engine (T050)."""

from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata

from app.islamic.verifier import FORBIDDEN_CONTROL_CODEPOINTS

TATWEEL = "\u0640"
ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
_ALEF_FORMS = str.maketrans({"\u0623": "\u0627", "\u0625": "\u0627", "\u0622": "\u0627", "\u0671": "\u0627"})
_YAA_FORMS = str.maketrans({"\u0649": "\u064A"})
_TAA_MARBUTA_FORMS = str.maketrans({"\u0629": "\u0647"})
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class ArabicNormalizationResult:
    """Structured Arabic normalization outputs across preservation and search tiers."""

    original: str
    nfc: str
    without_tatweel: str
    without_diacritics: str
    search_key: str
    removed_diacritics_count: int


def normalize_arabic_script(
    text: str,
    *,
    strip_diacritics: bool = False,
    normalize_alef: bool = True,
    normalize_yaa: bool = True,
    normalize_taa_marbuta: bool = False,
    strip_tatweel: bool = True,
) -> ArabicNormalizationResult:
    """Normalize Arabic Unicode text deterministically while guarding control codepoints."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    for ch in text:
        cp = ord(ch)
        if cp in FORBIDDEN_CONTROL_CODEPOINTS:
            raise ValueError(f"forbidden control code point U+{cp:04X} in Arabic text")

    nfc = _WHITESPACE_RE.sub(" ", unicodedata.normalize("NFC", text)).strip()
    without_tatweel = nfc.replace(TATWEEL, "") if strip_tatweel else nfc
    without_diacritics, removed_count = ARABIC_DIACRITICS_RE.subn("", without_tatweel)

    key = without_diacritics
    if normalize_alef:
        key = key.translate(_ALEF_FORMS)
    if normalize_yaa:
        key = key.translate(_YAA_FORMS)
    if normalize_taa_marbuta:
        key = key.translate(_TAA_MARBUTA_FORMS)
    search_key = _WHITESPACE_RE.sub(" ", key).strip()

    if strip_diacritics:
        # Caller requested diacritic-stripped primary form reflected cleanly in without_tatweel/search.
        return ArabicNormalizationResult(
            original=text,
            nfc=nfc,
            without_tatweel=without_diacritics,
            without_diacritics=without_diacritics,
            search_key=search_key,
            removed_diacritics_count=removed_count,
        )

    return ArabicNormalizationResult(
        original=text,
        nfc=nfc,
        without_tatweel=without_tatweel,
        without_diacritics=without_diacritics,
        search_key=search_key,
        removed_diacritics_count=removed_count,
    )


__all__ = [
    "ARABIC_DIACRITICS_RE",
    "ArabicNormalizationResult",
    "TATWEEL",
    "normalize_arabic_script",
]
