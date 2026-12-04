"""Tests for Arabic lemma & root (judhur) analysis backed by Quranic corpus (T053)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import (  # noqa: E402
    LemmaRootAnalysis,
    analyze_verse_lemmas_and_roots,
    lookup_word_lemma_root,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicLemmaRootTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_analyze_verse_1_1_returns_corpus_verified_roots(self) -> None:
        analyses = analyze_verse_lemmas_and_roots(self.corpus, 1, 1)
        self.assertEqual(len(analyses), 4)
        roots = [item.root_arabic for item in analyses]
        self.assertEqual(roots, ["سمو", "اله", "رحم", "رحم"])
        for item in analyses:
            self.assertIsInstance(item, LemmaRootAnalysis)
            self.assertEqual(item.confidence, "corpus_verified")
            self.assertEqual(item.provenance_source, "quranic-arabic-corpus-v0.4")
            self.assertGreater(item.corpus_occurrences, 0)

    def test_lookup_word_corpus_match_and_out_of_corpus_heuristic_fallback(self) -> None:
        rahim = lookup_word_lemma_root(self.corpus, "ٱلرَّحِيمِ")
        self.assertEqual(rahim.root_arabic, "رحم")
        self.assertEqual(rahim.confidence, "corpus_verified")
        self.assertGreater(rahim.corpus_occurrences, 0)

        non_quran = lookup_word_lemma_root(self.corpus, "الحاسوب")
        self.assertEqual(non_quran.confidence, "heuristic_low")
        self.assertEqual(non_quran.provenance_source, "heuristic_morph_fallback")
        self.assertEqual(non_quran.corpus_occurrences, 0)


if __name__ == "__main__":
    unittest.main()
