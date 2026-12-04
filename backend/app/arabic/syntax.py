"""Arabic grammatical case / syntax (ilmu nahwu) verification backed by corpus (T055)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus

CASE_ROLE_LABELS_ID: dict[str, str] = {
    "NOM": "marfu' (rafa')",
    "ACC": "manshub (nashab)",
    "GEN": "majrur (jar)",
}

_CASE_ALIASES: dict[str, str] = {
    "nom": "NOM",
    "nominative": "NOM",
    "rafa": "NOM",
    "rafa'": "NOM",
    "marfu": "NOM",
    "marfu'": "NOM",
    "acc": "ACC",
    "accusative": "ACC",
    "nashab": "ACC",
    "nasab": "ACC",
    "manshub": "ACC",
    "mansub": "ACC",
    "gen": "GEN",
    "genitive": "GEN",
    "jar": "GEN",
    "jarr": "GEN",
    "khafdh": "GEN",
    "majrur": "GEN",
}


def normalize_nahwu_case(raw_case: str) -> str | None:
    """Normalize English/Arabic/Indonesian case names into NOM, ACC, or GEN."""
    if not isinstance(raw_case, str) or not raw_case.strip():
        return None
    cleaned = raw_case.strip().lower().replace("-", " ")
    return _CASE_ALIASES.get(cleaned)


@dataclass(frozen=True, slots=True)
class NahwuWordRole:
    """Grammatical case role of one Quranic word token with Indonesian i'rab label."""

    word_position: int
    surface_arabic: str
    pos_tag: str
    case_role: str | None
    case_label_id: str | None
    verified_against_corpus: bool
    source_id: str


@dataclass(frozen=True, slots=True)
class NahwuClaimCheck:
    """Result comparing a claimed i'rab case against corpus-verified syntax role."""

    word_position: int
    supported: bool
    expected_case: str | None
    claimed_case: str
    reason: str


def _extract_case_from_segments(segments: tuple[dict[str, object], ...]) -> str | None:
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        feats = seg.get("features") or ()
        for feat in feats:
            norm = normalize_nahwu_case(str(feat))
            if norm in CASE_ROLE_LABELS_ID:
                return norm
    return None


def verify_verse_nahwu(
    corpus: IslamicCorpus,
    surah_number: int,
    ayah_number: int,
) -> tuple[NahwuWordRole, ...]:
    """Return verified syntax/case roles for every word in an ayah."""
    words = corpus.get_verse_morphology(surah_number, ayah_number)
    roles: list[NahwuWordRole] = []
    for word in words:
        case_code = normalize_nahwu_case(word.syntax_role or "")
        if case_code is None:
            case_code = _extract_case_from_segments(word.segments)
        label_id = CASE_ROLE_LABELS_ID.get(case_code) if case_code else None
        roles.append(
            NahwuWordRole(
                word_position=word.word_position,
                surface_arabic=word.surface_arabic,
                pos_tag=word.pos_tag,
                case_role=case_code,
                case_label_id=label_id,
                verified_against_corpus=True,
                source_id=word.source_id,
            )
        )
    return tuple(roles)


def verify_case_claim(
    corpus: IslamicCorpus,
    surah_number: int,
    ayah_number: int,
    word_position: int,
    claimed_case: str,
) -> NahwuClaimCheck:
    """Validate whether a claimed grammatical case (e.g. 'majrur', 'NOM') matches corpus."""
    norm_claim = normalize_nahwu_case(claimed_case)
    roles = verify_verse_nahwu(corpus, surah_number, ayah_number)
    target = next((r for r in roles if r.word_position == word_position), None)
    if target is None:
        return NahwuClaimCheck(
            word_position=word_position,
            supported=False,
            expected_case=None,
            claimed_case=claimed_case,
            reason=f"word_position {word_position} not found in {surah_number}:{ayah_number}",
        )
    if norm_claim is None:
        return NahwuClaimCheck(
            word_position=word_position,
            supported=False,
            expected_case=target.case_role,
            claimed_case=claimed_case,
            reason=f"unrecognized nahwu case claim {claimed_case!r}",
        )
    if target.case_role is None:
        return NahwuClaimCheck(
            word_position=word_position,
            supported=False,
            expected_case=None,
            claimed_case=claimed_case,
            reason="target word has no inflected case role (NOM/ACC/GEN) recorded in corpus",
        )
    if target.case_role != norm_claim:
        return NahwuClaimCheck(
            word_position=word_position,
            supported=False,
            expected_case=target.case_role,
            claimed_case=claimed_case,
            reason=(
                f"case mismatch: claimed {norm_claim} ({CASE_ROLE_LABELS_ID[norm_claim]}) "
                f"!= corpus {target.case_role} ({target.case_label_id})"
            ),
        )
    return NahwuClaimCheck(
        word_position=word_position,
        supported=True,
        expected_case=target.case_role,
        claimed_case=claimed_case,
        reason=f"confirmed {target.case_role} ({target.case_label_id})",
    )


__all__ = [
    "CASE_ROLE_LABELS_ID",
    "NahwuClaimCheck",
    "NahwuWordRole",
    "normalize_nahwu_case",
    "verify_case_claim",
    "verify_verse_nahwu",
]
