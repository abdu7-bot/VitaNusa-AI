"""Deterministic Arabic & Quranic tokenizer with character offsets (T052)."""

from __future__ import annotations

from dataclasses import dataclass
import re

from .normalizer import ARABIC_DIACRITICS_RE, normalize_arabic_script

_WHITESPACE_SPAN_RE = re.compile(r"\S+")
_STRIP_PUNCT_CHARS = frozenset(".,!?;:()[]{}\"'«»‹›،؛؟")


def _is_stop_mark_char(ch: str) -> bool:
    cp = ord(ch)
    return (
        (0x06D6 <= cp <= 0x06DC)
        or cp == 0x06DD
        or (0x06DF <= cp <= 0x06E8)
        or (0x06EA <= cp <= 0x06ED)
    )


def _is_stop_or_ornament_token(token: str) -> bool:
    if not token:
        return False
    return all(_is_stop_mark_char(ch) or ch.isdigit() for ch in token)


@dataclass(frozen=True, slots=True)
class ArabicToken:
    """Single tokenized unit in NFC Arabic text with exact span offsets."""

    index: int
    surface: str
    normalized: str
    char_start: int
    char_end: int
    has_diacritics: bool
    is_quran_stop_mark: bool


def tokenize_arabic(text: str) -> tuple[ArabicToken, ...]:
    """Split Arabic text into normalized tokens while isolating waqf/stop signs and spans."""
    if not text or not str(text).strip():
        return ()

    nfc = normalize_arabic_script(text).nfc
    if not nfc:
        return ()

    tokens: list[ArabicToken] = []
    for match in _WHITESPACE_SPAN_RE.finditer(nfc):
        start, end = match.start(), match.end()
        raw = match.group(0)

        while start < end and raw[0] in _STRIP_PUNCT_CHARS:
            raw = raw[1:]
            start += 1
        while start < end and raw[-1] in _STRIP_PUNCT_CHARS:
            raw = raw[:-1]
            end -= 1

        if not raw:
            continue

        is_stop = _is_stop_or_ornament_token(raw)
        has_diacritics = bool(ARABIC_DIACRITICS_RE.search(raw))
        normalized = "" if is_stop else normalize_arabic_script(raw).search_key
        tokens.append(
            ArabicToken(
                index=len(tokens),
                surface=raw,
                normalized=normalized,
                char_start=start,
                char_end=end,
                has_diacritics=has_diacritics,
                is_quran_stop_mark=is_stop,
            )
        )

    return tuple(tokens)


__all__ = [
    "ArabicToken",
    "tokenize_arabic",
]
