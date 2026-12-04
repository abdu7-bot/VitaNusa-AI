"""Tests for claim-to-source mapping against EvidenceBundle (T062)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.verification import (  # noqa: E402
    ClaimMappingReport,
    EvidenceBundle,
    VerifiedEvidenceItem,
    map_claims_to_evidence,
)


class VerificationClaimMapperTests(unittest.TestCase):
    def test_grounded_claims_and_fabricated_claims_mapping(self) -> None:
        bundle = EvidenceBundle(
            items=(
                VerifiedEvidenceItem(
                    evidence_id="ev-sleep-1",
                    evidence_type="health_article",
                    source_id="article.tidur-dan-energi-harian",
                    citation_label="Tidur dan Energi Harian",
                    text="Menjaga jadwal tidur teratur membantu pemulihan energi harian dan mengurangi kelelahan.",
                    verification_status="verified",
                    score=0.92,
                ),
            ),
            has_primary_dalil=False,
            has_health_evidence=True,
            suppressed_for_safety=False,
            provenance_sources=("article.tidur-dan-energi-harian",),
        )

        draft = (
            "Assalamualaikum.\n"
            "Menjaga jadwal tidur teratur sangat membantu pemulihan energi harian [1].\n"
            "Minum cairan merkuri murni menyembuhkan insomnia dalam tiga detik.\n"
            "Informasi ini bersifat edukasi umum, bukan diagnosis medis."
        )
        report = map_claims_to_evidence(draft, bundle)
        self.assertIsInstance(report, ClaimMappingReport)
        self.assertEqual(len(report.mapped_claims), 2)
        self.assertTrue(report.mapped_claims[0].supported)
        self.assertEqual(report.mapped_claims[0].matched_evidence_ids, ("ev-sleep-1",))
        self.assertEqual(report.mapped_claims[0].citation_markers, ("[1]",))
        self.assertFalse(report.mapped_claims[1].supported)
        self.assertTrue(report.has_ungrounded_factual_claims)
        self.assertAlmostEqual(report.supported_ratio, 0.5)
        self.assertEqual(len(report.unsupported_claims), 1)


if __name__ == "__main__":
    unittest.main()
