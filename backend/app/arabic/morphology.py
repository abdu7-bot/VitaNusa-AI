"""Arabic morphological segmentation (ilmu sharf) verification backed by corpus (T054)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .normalizer import normalize_arabic_script

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus


@dataclass(frozen=True, slots=True)
class SharfVerificationResult:
    """Morphological decomposition (prefixes, stem, suffixes, root, POS) for one word."""

    word_position: int
    surface_arabic: str
    pos_tag: str
    root_arabic: str | None
    lemma: str | None
    prefixes: tuple[str, ...]
    stem: str
    suffixes: tuple[str, ...]
    morphological_features: tuple[str, ...]
    verified_against_corpus: bool
    source_id: str


@dataclass(frozen=True, slots=True)
class SharfClaimCheck:
    """Validation result comparing claimed root/POS against verified sharf segmentation."""

    word_position: int
    supported: bool
    expected_root: str | None
    expected_pos: str
    claimed_root: str | None
    claimed_pos: str | None
    mismatch_reasons: tuple[str, ...]


def verify_verse_sharf(
    corpus: IslamicCorpus,
    surah_number: int,
    ayah_number: int,
) -> tuple[SharfVerificationResult, ...]:
    """Return verified sharf decomposition for every word token in an ayah."""
    words = corpus.get_verse_morphology(surah_number, ayah_number)
    results: list[SharfVerificationResult] = []
    for word in words:
        prefixes: list[str] = []
        stems: list[str] = []
        suffixes: list[str] = []
        features: list[str] = []

        for seg in word.segments:
            if not isinstance(seg, dict):
                continue
            form = str(seg.get("form_arabic") or "").strip()
            raw_feats = seg.get("features") or ()
            feat_list = [str(f).strip() for f in raw_feats if str(f).strip()]
            feat_set = set(feat_list)
            for f in feat_list:
                if f not in features:
                    features.append(f)

            if "PREFIX" in feat_set and form:
                prefixes.append(form)
            elif "SUFFIX" in feat_set and form:
                suffixes.append(form)
            elif form:
                stems.append(form)

        stem_text = "".join(stems) if stems else word.surface_arabic
        results.append(
            SharfVerificationResult(
                word_position=word.word_position,
                surface_arabic=word.surface_arabic,
                pos_tag=word.pos_tag,
                root_arabic=word.root_arabic,
                lemma=word.lemma,
                prefixes=tuple(prefixes),
                stem=stem_text,
                suffixes=tuple(suffixes),
                morphological_features=tuple(features),
                verified_against_corpus=True,
                source_id=word.source_id,
            )
        )
    return tuple(results)


def verify_word_sharf_claim(
    corpus: IslamicCorpus,
    surah_number: int,
    ayah_number: int,
    word_position: int,
    *,
    claimed_root: str | None = None,
    claimed_pos: str | None = None,
) -> SharfClaimCheck:
    """Verify claimed root_arabic and/or pos_tag against verified corpus morphology."""
    sharf_list = verify_verse_sharf(corpus, surah_number, ayah_number)
    target = next((item for item in sharf_list if item.word_position == word_position), None)
    if target is None:
        return SharfClaimCheck(
            word_position=word_position,
            supported=False,
            expected_root=None,
            expected_pos="",
            claimed_root=claimed_root,
            claimed_pos=claimed_pos,
            mismatch_reasons=(
                f"word_position {word_position} not found in {surah_number}:{ayah_number}",
            ),
        )

    reasons: list[str] = []
    if claimed_root is not None:
        norm_claimed = normalize_arabic_script(claimed_root).search_key.replace(" ", "")
        expected_norm = (
            normalize_arabic_script(target.root_arabic).search_key.replace(" ", "")
            if target.root_arabic
            else ""
        )
        if not expected_norm or norm_claimed != expected_norm:
            reasons.append(
                f"root mismatch: claimed {claimed_root!r} != corpus {target.root_arabic!r}"
            )

    if claimed_pos is not None:
        if claimed_pos.strip().upper() != target.pos_tag.strip().upper():
            reasons.append(
                f"POS mismatch: claimed {claimed_pos!r} != corpus {target.pos_tag!r}"
            )

    if claimed_root is None and claimed_pos is None:
        reasons.append("at least one of claimed_root or claimed_pos must be provided")

    return SharfClaimCheck(
        word_position=word_position,
        supported=(len(reasons) == 0),
        expected_root=target.root_arabic,
        expected_pos=target.pos_tag,
        claimed_root=claimed_root,
        claimed_pos=claimed_pos,
        mismatch_reasons=tuple(reasons),
    )


__all__ = [
    "SharfClaimCheck",
    "SharfVerificationResult",
    "verify_verse_sharf",
    "verify_word_sharf_claim",
]
