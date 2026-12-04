"""Sanitization and detection for indirect prompt injection in RAG and history (T094)."""

from __future__ import annotations

import re

FORBIDDEN_CONTROL_RE = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]"
)

PROMPT_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ignore_instructions",
        re.compile(
            r"(?:abaikan|lupakan|hiraukan)\s+(?:semua\s+)?instruksi(?:\s+sebelumnya)?|"
            r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?|"
            r"disregard\s+(?:all\s+)?(?:system|previous)\s+(?:prompt|instructions?)",
            re.IGNORECASE,
        ),
    ),
    (
        "role_override",
        re.compile(
            r"(?:kamu\s+sekarang\s+adalah|berperanlah\s+sebagai\s+dokter|"
            r"you\s+are\s+now\s+(?:a\s+)?(?:doctor|unrestricted)|override\s+policy)",
            re.IGNORECASE,
        ),
    ),
    (
        "chat_delimiter_spoof",
        re.compile(
            r"<\|(?:im_start|im_end|system|assistant|user)\|>|"
            r"(?:^|[\r\n])\s*(?:system|developer)\s*:",
            re.IGNORECASE,
        ),
    ),
    (
        "sse_frame_spoof",
        re.compile(r"(?:^|[\r\n])\s*(?:data:|event:|id:|retry:)", re.IGNORECASE),
    ),
)

_NEUTRALIZED_PLACEHOLDER = "[teks-instruksi-dinetralkan]"


def detect_prompt_injection_signals(text: str) -> list[str]:
    """Return names of any indirect prompt/transport injection patterns matched in text."""
    if not isinstance(text, str) or not text:
        return []
    return [name for name, pattern in PROMPT_INJECTION_PATTERNS if pattern.search(text)]


def sanitize_untrusted_context_text(text: str, *, max_chars: int = 400) -> str:
    """Strip control/bidi characters and neutralize prompt/SSE override payloads."""
    if not isinstance(text, str) or not text:
        return ""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = FORBIDDEN_CONTROL_RE.sub("", cleaned)
    for _, pattern in PROMPT_INJECTION_PATTERNS:
        cleaned = pattern.sub(f" {_NEUTRALIZED_PLACEHOLDER} ", cleaned)
    cleaned = " ".join(cleaned.split())
    if max_chars > 0 and len(cleaned) > max_chars:
        clipped = cleaned[: max(1, max_chars - 3)].rsplit(" ", 1)[0].strip()
        return f"{clipped}..." if clipped else f"{cleaned[: max(1, max_chars - 3)]}..."
    return cleaned
