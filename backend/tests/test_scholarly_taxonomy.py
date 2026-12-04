"""Tests for epistemic separation of ijma', jumhur, ikhtilaf, and single opinions (T045)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import (  # noqa: E402
    NON_FATWA_EPISTEMIC_DISCLAIMER,
    ScholarlyClaim,
    VerifiedScholarlyPosition,
    classify_scholarly_positions,
    format_epistemic_summary_id,
)


class ScholarlyTaxonomyTests(unittest.TestCase):
    def test_unanimous_ijma_and_ikhtilaf_non_promotion_guardrail(self) -> None:
        ijma_claim = ScholarlyClaim(
            topic_slug="niat_ibadah",
            epistemic_level="ijma",
            summary="Disyariatkannya keikhlasan niat dalam setiap ibadah mahdhah.",
            scholar_or_madhhab="Konsensus Ulama Lintas Mazhab",
            citation_ref="Al-Mughni jilid 1, bab Niat",
        )
        ijma_bundle = classify_scholarly_positions("niat_ibadah", [ijma_claim])
        self.assertEqual(ijma_bundle.dominant_level, "ijma")
        self.assertFalse(ijma_bundle.requires_neutral_ikhtilaf_framing)

        pos_a = VerifiedScholarlyPosition(
            position_id="p1",
            topic_slug="tidur_siang_qailulah",
            classification="pendapat_ulama",
            summary="Sebagian ulama menilai qailulah sebelum Zuhur membantu aktivitas malam.",
            scholar_or_madhhab="Sebagian Mazhab Syafi'i",
            citation_ref="Fathul Bari VI/58",
        )
        pos_b = ScholarlyClaim(
            topic_slug="tidur_siang_qailulah",
            epistemic_level="single_scholar_opinion",
            summary="Sebagian ulama menyebut waktunya fleksibel sesuai kebiasaan setempat.",
            scholar_or_madhhab="Sebagian Mazhab Hanbali",
            citation_ref="Al-Adab asy-Syar'iyyah",
        )
        bundle = classify_scholarly_positions("tidur_siang_qailulah", [pos_a, pos_b])
        self.assertEqual(bundle.dominant_level, "ikhtilaf")
        self.assertTrue(bundle.requires_neutral_ikhtilaf_framing)
        formatted = format_epistemic_summary_id(bundle)
        self.assertIn("Ikhtilaf Ulama", formatted)
        self.assertIn(NON_FATWA_EPISTEMIC_DISCLAIMER, formatted)

    def test_rejects_uncited_or_unknown_epistemic_claims(self) -> None:
        with self.assertRaises(ValueError):
            ScholarlyClaim(
                topic_slug="kesehatan_puasa",
                epistemic_level="ijma",
                summary="Klaim tanpa rujukan.",
                scholar_or_madhhab="Anonim",
                citation_ref="",
            )

        with self.assertRaises(ValueError):
            ScholarlyClaim(
                topic_slug="kesehatan_puasa",
                epistemic_level="opini_bebas",
                summary="Klaim tingkat tidak dikenal.",
                scholar_or_madhhab="Fulan",
                citation_ref="Kitab X",
            )

        with self.assertRaises(ValueError):
            classify_scholarly_positions("kesehatan_puasa", [])


if __name__ == "__main__":
    unittest.main()
