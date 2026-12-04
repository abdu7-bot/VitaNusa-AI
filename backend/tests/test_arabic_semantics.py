"""Tests for contextual semantic verification of Arabic terms (T057)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import (  # noqa: E402
    SemanticVerificationResult,
    verify_contextual_semantics,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicSemanticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_supported_and_fabricated_contextual_meanings(self) -> None:
        ok_res = verify_contextual_semantics(
            self.corpus,
            surah_number=1,
            ayah_number=1,
            term_arabic="ٱلرَّحِيمِ",
            claimed_meaning_id="Maha Penyayang",
        )
        self.assertIsInstance(ok_res, SemanticVerificationResult)
        self.assertTrue(ok_res.contextual_supported)
        self.assertEqual(ok_res.root_arabic, "رحم")
        self.assertIn("penyayang", ok_res.lexicon_meanings)
        self.assertIn("quranic-arabic-corpus-v0.4", ok_res.provenance)

        bad_res = verify_contextual_semantics(
            self.corpus,
            surah_number=1,
            ayah_number=1,
            term_arabic="ٱلرَّحِيمِ",
            claimed_meaning_id="obat kimia sintetis",
        )
        self.assertFalse(bad_res.contextual_supported)
        self.assertGreaterEqual(len(bad_res.warnings), 1)


if __name__ == "__main__":
    unittest.main()
