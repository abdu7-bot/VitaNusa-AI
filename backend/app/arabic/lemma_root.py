"""Arabic lemma and triliteral/quadriliteral root (judhur) analysis (T053)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .normalizer import normalize_arabic_script

if TYPE_CHECKING:
    from app.islamic.corpus import IslamicCorpus

_PREFIXES = ("وال", "بال", "كال", "فال", "ولل", "لل", "ال", "و", "ب", "ل", "ك", "ف")
_SUFFIXES = ("ون", "ين", "ات", "ان", "هم", "كم", "هن", "كن", "ها", "نا", "ة", "ه", "ي")


@dataclass(frozen=True, slots=True)
class LemmaRootAnalysis:
    """Result of lemma & root lookup with provenance and confidence tier."""

    surface: str
    normalized: str
    lemma: str | None
    root_arabic: str | None
    pos_tag: str | None
    confidence: str
    provenance_source: str
    corpus_occurrences: int


def analyze_verse_lemmas_and_roots(
    corpus: IslamicCorpus,
    surah_number: int,
    ayah_number: int,
) -> tuple[LemmaRootAnalysis, ...]:
    """Extract verified lemma and root analyses for every word in a Quranic ayah."""
    words = corpus.get_verse_morphology(surah_number, ayah_number)
    root_count_cache: dict[str, int] = {}
    results: list[LemmaRootAnalysis] = []

    for word in words:
        occ = 0
        if word.root_arabic:
            if word.root_arabic not in root_count_cache:
                root_count_cache[word.root_arabic] = len(
                    corpus.find_by_root(word.root_arabic, limit=100)
                )
            occ = root_count_cache[word.root_arabic]

        norm = normalize_arabic_script(word.surface_arabic).search_key
        results.append(
            LemmaRootAnalysis(
                surface=word.surface_arabic,
                normalized=norm,
                lemma=word.lemma,
                root_arabic=word.root_arabic,
                pos_tag=word.pos_tag,
                confidence="corpus_verified",
                provenance_source=word.source_id,
                corpus_occurrences=occ,
            )
        )
    return tuple(results)


def _generate_root_candidates(stem: str) -> list[str]:
    candidates: list[str] = []

    def _add(val: str) -> None:
        if len(val) >= 2 and val not in candidates:
            candidates.append(val)

    _add(stem)
    stripped_forms = [stem]
    for pref in _PREFIXES:
        if stem.startswith(pref) and len(stem) - len(pref) >= 2:
            stripped_forms.append(stem[len(pref) :])
    expanded_forms: list[str] = list(stripped_forms)
    for form in stripped_forms:
        for suf in _SUFFIXES:
            if form.endswith(suf) and len(form) - len(suf) >= 2:
                expanded_forms.append(form[: -len(suf)])

    for form in expanded_forms:
        _add(form)
        if len(form) >= 4:
            # Drop single weak infix/prefix letter (ا, و, ي, م, ت) conservatively.
            for idx in range(len(form)):
                if form[idx] in {"ا", "و", "ي", "م", "ت"}:
                    reduced = form[:idx] + form[idx + 1 :]
                    if len(reduced) == 3:
                        _add(reduced)
    return candidates


def lookup_word_lemma_root(
    corpus: IslamicCorpus,
    arabic_word: str,
    *,
    root_hint: str | None = None,
) -> LemmaRootAnalysis:
    """Resolve an Arabic word's root/lemma via corpus lookup or conservative heuristic fallback."""
    norm_res = normalize_arabic_script(arabic_word)
    word_clean = norm_res.search_key.replace(" ", "")

    candidates: list[str] = []
    if root_hint and root_hint.strip():
        hint_clean = normalize_arabic_script(root_hint).search_key.replace(" ", "")
        if hint_clean:
            candidates.append(hint_clean)
    for cand in _generate_root_candidates(word_clean):
        if cand not in candidates:
            candidates.append(cand)

    for candidate_root in candidates:
        hits = corpus.find_by_root(candidate_root, limit=100)
        if not hits:
            continue
        exact_surface_hit = next(
            (
                h
                for h in hits
                if normalize_arabic_script(h.surface_arabic).search_key == word_clean
            ),
            None,
        )
        chosen = exact_surface_hit or hits[0]
        confidence = "corpus_verified" if exact_surface_hit else "corpus_root_matched"
        return LemmaRootAnalysis(
            surface=norm_res.nfc,
            normalized=word_clean,
            lemma=chosen.lemma,
            root_arabic=chosen.root_arabic,
            pos_tag=chosen.pos_tag,
            confidence=confidence,
            provenance_source=chosen.source_id,
            corpus_occurrences=len(hits),
        )

    heuristic_stem = candidates[-1] if candidates else word_clean
    return LemmaRootAnalysis(
        surface=norm_res.nfc,
        normalized=word_clean,
        lemma=heuristic_stem or None,
        root_arabic=heuristic_stem if 2 <= len(heuristic_stem) <= 4 else None,
        pos_tag=None,
        confidence="heuristic_low",
        provenance_source="heuristic_morph_fallback",
        corpus_occurrences=0,
    )


__all__ = [
    "LemmaRootAnalysis",
    "analyze_verse_lemmas_and_roots",
    "lookup_word_lemma_root",
]
