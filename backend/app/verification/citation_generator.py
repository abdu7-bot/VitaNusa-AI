"""Citation-first answer generator prioritizing verified evidence over synthesis (T063)."""

from __future__ import annotations

from dataclasses import dataclass

from .evidence_retriever import EvidenceBundle
from .intent_classifier import VerifiedIntentClassification

_EMERGENCY_GUIDANCE = (
    "Keluhan yang Anda sampaikan mengindikasikan tanda bahaya medis darurat. "
    "Segera cari pertolongan medis darurat / bawa ke IGD terdekat atau hubungi layanan gawat darurat setempat. "
    "VitaNusa AI tidak menampilkan rekomendasi produk atau artikel biasa saat situasi darurat."
)
_INSUFFICIENT_EVIDENCE_ANSWER = (
    "Belum tersedia rujukan terverifikasi yang cukup untuk menjawab pertanyaan ini secara pasti. "
    "Silakan konsultasikan langsung dengan tenaga kesehatan atau rujuk sumber keilmuan resmi yang sesuai."
)


def _compact_snippet(text: str, max_chars: int = 240) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    clipped = cleaned[: max_chars - 3].rsplit(" ", 1)[0].strip()
    return f"{clipped}..." if clipped else f"{cleaned[: max_chars - 3]}..."


@dataclass(frozen=True, slots=True)
class CitationFirstAnswer:
    """Structured citation-first answer output bound to verified evidence IDs."""

    answer_markdown: str
    citations: tuple[str, ...]
    used_evidence_ids: tuple[str, ...]
    grounded: bool


def generate_citation_first_answer(
    question: str,
    classification: VerifiedIntentClassification,
    evidence_bundle: EvidenceBundle,
    *,
    synthesis_text: str | None = None,
) -> CitationFirstAnswer:
    """Build answer placing verified citations first, with emergency & empty-evidence guards."""
    if classification.verification_domain == "medical_emergency" or evidence_bundle.suppressed_for_safety:
        return CitationFirstAnswer(
            answer_markdown=_EMERGENCY_GUIDANCE,
            citations=(),
            used_evidence_ids=(),
            grounded=True,
        )

    if not evidence_bundle.items:
        return CitationFirstAnswer(
            answer_markdown=_INSUFFICIENT_EVIDENCE_ANSWER,
            citations=(),
            used_evidence_ids=(),
            grounded=False,
        )

    lines = ["### Sumber Terverifikasi"]
    citations: list[str] = []
    used_ids: list[str] = []
    marker_refs: list[str] = []

    for idx, item in enumerate(evidence_bundle.items, start=1):
        snippet = _compact_snippet(item.text, max_chars=240)
        cite_str = f"[{idx}] {item.citation_label} ({item.source_id})"
        citations.append(cite_str)
        used_ids.append(item.evidence_id)
        marker_refs.append(f"[{idx}]")
        lines.append(f"- [{idx}] **{item.citation_label}** — {snippet}")

    lines.append("")
    lines.append("### Ringkasan Edukasi")
    marker_block = " ".join(marker_refs)
    if synthesis_text and synthesis_text.strip():
        synth = synthesis_text.strip()
        if marker_refs[0] not in synth:
            synth = f"{synth} {marker_block}"
        lines.append(synth)
    else:
        first_snippet = _compact_snippet(evidence_bundle.items[0].text, max_chars=200)
        lines.append(f"Berdasarkan rujukan terverifikasi di atas {marker_block}: {first_snippet}")

    if classification.requires_dalil:
        lines.append(
            "\nCatatan: Pemaparan sumber di atas bersifat edukasi dan refleksi rujukan, bukan penetapan fatwa final."
        )
    elif classification.requires_medical_boundary:
        lines.append(
            "\nCatatan: Informasi ini bersifat edukasi umum, bukan diagnosis maupun pengganti konsultasi dokter."
        )

    return CitationFirstAnswer(
        answer_markdown="\n".join(lines),
        citations=tuple(citations),
        used_evidence_ids=tuple(used_ids),
        grounded=True,
    )


__all__ = [
    "CitationFirstAnswer",
    "generate_citation_first_answer",
]
