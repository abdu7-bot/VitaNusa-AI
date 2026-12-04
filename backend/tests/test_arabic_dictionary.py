"""Tests for curated Arabic-Indonesian root dictionary lookup & corpus enrichment (T056)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import ArabicLexiconEntry, lookup_arabic_dictionary  # noqa: E402
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicDictionaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_lookup_by_root_lemma_and_corpus_attestation_enrichment(self) -> None:
        for root in ("رحم", "شفي", "طيب", "أمن"):
            entry = lookup_arabic_dictionary(root, corpus=self.corpus)
            self.assertIsInstance(entry, ArabicLexiconEntry)
            assert entry is not None
            self.assertGreater(entry.corpus_occurrence_count, 0)
            self.assertGreaterEqual(len(entry.sample_quran_refs), 1)
            self.assertEqual(entry.verification_status, "verified")

        by_surface = lookup_arabic_dictionary("ٱلرَّحِيمِ", corpus=self.corpus)
        self.assertIsNotNone(by_surface)
        assert by_surface is not None
        self.assertEqual(by_surface.root_arabic, "رحم")
        self.assertIn("penyayang", by_surface.primary_meanings_id)

        self.assertIsNone(lookup_arabic_dictionary("برمج", corpus=self.corpus))
        self.assertIsNone(lookup_arabic_dictionary(""))


if __name__ == "__main__":
    unittest.main()
