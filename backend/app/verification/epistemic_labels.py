"""Strict epistemic separation between dalil, scholarly opinion, analysis, and inference (T064)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import re

VALID_ANSWER_LAYERS = frozenset(
    {
        "dalil",
        "scholarly_opinion",
        "analysis",
        "inference",
    }
)

_LAYER_HEADERS = {
    "dalil": "[Dalil Primer]",
    "scholarly_opinion": "[Pendapat Ulama / Tafsir]",
    "analysis": "[Analisis Edukatif]",
    "inference": "[Inferensi / Refleksi Kontekstual]",
}
_SPECULATIVE_DALIL_RE = re.compile(
    r"\b(?:mungkin|menurut\s+saya|perkiraan\s+pribadi|asumsi|kemungkinan\s+besar|barangkali)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class LabeledAnswerSection:
    """Typed answer section enforcing epistemic boundary and citation attribution."""

    layer: str
    title: str
    content: str
    citations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        layer_clean = str(self.layer).strip().lower()
        if layer_clean not in VALID_ANSWER_LAYERS:
            raise ValueError(f"unsupported answer layer: {self.layer!r}")
        object.__setattr__(self, "layer", layer_clean)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "content", str(self.content).strip())
        cleaned_cites = tuple(str(c).strip() for c in self.citations if str(c).strip())
        object.__setattr__(self, "citations", cleaned_cites)


@dataclass(frozen=True, slots=True)
class EpistemicSeparationReport:
    """Validation and formatted output for multi-layer answer sections."""

    valid: bool
    sections: tuple[LabeledAnswerSection, ...]
    violations: tuple[str, ...]
    formatted_markdown: str


def validate_and_format_epistemic_sections(
    sections: Sequence[LabeledAnswerSection],
) -> EpistemicSeparationReport:
    """Enforce epistemic boundaries per layer and format distinctly labeled Markdown."""
    if not sections:
        return EpistemicSeparationReport(
            valid=False,
            sections=(),
            violations=("At least one LabeledAnswerSection is required",),
            formatted_markdown="",
        )

    violations: list[str] = []
    blocks: list[str] = []

    for idx, sec in enumerate(sections):
        if not sec.content:
            violations.append(f"Section {idx} ({sec.layer}) has empty content")
        if sec.layer == "dalil":
            if not sec.citations:
                violations.append(f"Dalil section {sec.title or idx!r} must include primary citations")
            if _SPECULATIVE_DALIL_RE.search(sec.content):
                violations.append(
                    f"Dalil section {sec.title or idx!r} must not contain speculative language"
                )
        elif sec.layer == "scholarly_opinion":
            if not sec.citations:
                violations.append(
                    f"Scholarly opinion section {sec.title or idx!r} must cite a scholar or kitab"
                )

        header = _LAYER_HEADERS[sec.layer]
        title_suffix = f" — {sec.title}" if sec.title else ""
        lines = [f"#### {header}{title_suffix}", sec.content]
        if sec.citations:
            lines.append("Rujukan: " + "; ".join(sec.citations))
        blocks.append("\n".join(lines))

    valid = len(violations) == 0
    return EpistemicSeparationReport(
        valid=valid,
        sections=tuple(sections),
        violations=tuple(violations),
        formatted_markdown="\n\n".join(blocks) if valid else "",
    )


__all__ = [
    "EpistemicSeparationReport",
    "LabeledAnswerSection",
    "VALID_ANSWER_LAYERS",
    "validate_and_format_epistemic_sections",
]
