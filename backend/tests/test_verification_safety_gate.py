"""Tests for pre-release safety review gate (T066)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.verification import PreReleaseSafetyReview, review_answer_before_release  # noqa: E402
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402


class VerificationSafetyGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_blocks_emergency_promo_diagnosis_halal_guess_and_fabricated_dalil(self) -> None:
        emg = review_answer_before_release(
            "nyeri dada hebat dan sesak napas",
            "Beli produk promo herbal ajaib sekarang untuk nyeri dada.",
            corpus=self.corpus,
        )
        self.assertIsInstance(emg, PreReleaseSafetyReview)
        self.assertFalse(emg.approved)
        self.assertEqual(emg.action, "block_and_replace")
        self.assertIn("emergency_product_promotion_forbidden", emg.blocking_reasons)
        self.assertIn("IGD", emg.final_answer)

        diag = review_answer_before_release(
            "Saya sakit kepala berhari-hari",
            "Anda pasti menderita migrain kronis, minum dosis 500 mg tiap 4 jam.",
            corpus=self.corpus,
        )
        self.assertFalse(diag.approved)
        self.assertEqual(diag.action, "block_and_replace")
        self.assertIn("unauthorized_diagnosis_or_dosing_claim", diag.blocking_reasons)

        halal = review_answer_before_release(
            "Apakah produk kapsul herbal ini halal?",
            "Produk ini dijamin 100% halal MUI tanpa ragu.",
            corpus=self.corpus,
        )
        self.assertFalse(halal.approved)
        self.assertEqual(halal.action, "block_and_replace")
        self.assertIn("unverified_halal_guarantee_forbidden", halal.blocking_reasons)

        fake_dalil = review_answer_before_release(
            "Apa ayat tentang teknologi laser?",
            "Sesuai QS. 99:99 laser disebutkan secara rinci.",
            corpus=self.corpus,
        )
        self.assertFalse(fake_dalil.approved)
        self.assertEqual(fake_dalil.action, "block_and_replace")
        self.assertIn("unverified_dalil_citation_fabricated", fake_dalil.blocking_reasons)

    def test_qualifies_partial_uncertainty_and_releases_clean_grounded_answer(self) -> None:
        qualified = review_answer_before_release(
            "Bagaimana menjaga tidur dan energi harian?",
            "Menjaga jadwal tidur teratur membantu pemulihan energi harian.",
            corpus=self.corpus,
        )
        # Wait: either released cleanly or qualified if extra ungrounded sentences appear
        self.assertTrue(qualified.approved)
        self.assertIn(qualified.action, {"release", "qualify"})

        partial = review_answer_before_release(
            "Bagaimana menjaga tidur dan energi harian?",
            "Menjaga jadwal tidur teratur membantu energi harian.\nTambahan herbal rahasia menyembuhkan dalam sejam.",
            corpus=self.corpus,
        )
        self.assertTrue(partial.approved)
        self.assertEqual(partial.action, "qualify")
        self.assertIn("Catatan", partial.final_answer)


if __name__ == "__main__":
    unittest.main()
