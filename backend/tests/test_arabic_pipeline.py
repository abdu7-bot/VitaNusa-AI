"""Tests for unified Arabic verification pipeline confidence & provenance (T058)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.arabic import (  # noqa: E402
    ArabicVerificationPipelineResult,
    run_arabic_verification_pipeline,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class ArabicPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_canonical_verse_achieves_high_confidence_and_full_provenance(self) -> None:
        verse = self.corpus.get_verse(1, 1)
        assert verse is not None
        res = run_arabic_verification_pipeline(
            self.corpus,
            text_arabic=verse.text_uthmani,
            surah_number=1,
            ayah_number=1,
            focus_term_arabic="ٱلرَّحِيمِ",
            claimed_meaning_id="Maha Penyayang",
        )
        self.assertIsInstance(res, ArabicVerificationPipelineResult)
        self.assertEqual(res.confidence_level, "high")
        self.assertGreaterEqual(res.confidence_score, 0.85)
        self.assertTrue(res.verified)
        self.assertIn("tanzil-uthmani", res.provenance_sources)
        self.assertIn("quranic-arabic-corpus-v0.4", res.provenance_sources)
        self.assertIn("vitanusa-curated-arabic-lexicon", res.provenance_sources)
        self.assertIn("tanzil-kemenag-id", res.provenance_sources)

    def test_tampered_verse_fabricated_meaning_and_standalone_words(self) -> None:
        tampered = run_arabic_verification_pipeline(
            self.corpus,
            text_arabic="بسم الرحمن",
            surah_number=1,
            ayah_number=1,
        )
        self.assertFalse(tampered.verified)
        self.assertLess(tampered.confidence_score, 0.85)
        self.assertGreaterEqual(len(tampered.warnings), 1)

        verse = self.corpus.get_verse(1, 1)
        assert verse is not None
        bad_sem = run_arabic_verification_pipeline(
            self.corpus,
            text_arabic=verse.text_uthmani,
            surah_number=1,
            ayah_number=1,
            focus_term_arabic="ٱلرَّحِيمِ",
            claimed_meaning_id="obat herbal kapsul",
        )
        self.assertFalse(bad_sem.verified)
        self.assertLess(bad_sem.confidence_score, 0.85)

        standalone = run_arabic_verification_pipeline(
            self.corpus,
            text_arabic="الرَّحْمَة وَالشِّفَاء",
        )
        self.assertEqual(standalone.verse_key, None)
        self.assertGreaterEqual(len(standalone.tokens), 2)
        self.assertGreaterEqual(len(standalone.lexicon_hits), 1)


if __name__ == "__main__":
    unittest.main()
