"""Tests for epistemic uncertainty assessment & honest disclosures (T065)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import ConflictReport, SourceConflict  # noqa: E402
from app.verification import (  # noqa: E402
    ClaimMappingReport,
    EvidenceBundle,
    VerifiedEvidenceItem,
    assess_answer_uncertainty,
    classify_verified_intent,
    map_claims_to_evidence,
)


class VerificationUncertaintyTests(unittest.TestCase):
    def test_high_moderate_and_low_uncertainty_levels(self) -> None:
        dalil_intent = classify_verified_intent("Apa ayat tentang sabar?")
        empty_bundle = EvidenceBundle((), False, False, False, ())
        high_res = assess_answer_uncertainty(dalil_intent, empty_bundle)
        self.assertEqual(high_res.level, "high")
        self.assertTrue(high_res.should_abstain_or_qualify)
        self.assertIn("missing_primary_dalil", high_res.missing_evidence_reasons)
        self.assertTrue(high_res.honest_disclosure_id)

        health_intent = classify_verified_intent("Bagaimana menjaga tidur harian?")
        health_bundle = EvidenceBundle(
            items=(
                VerifiedEvidenceItem(
                    evidence_id="ev-1",
                    evidence_type="health_article",
                    source_id="article.tidur-dan-energi-harian",
                    citation_label="Tidur dan Energi Harian",
                    text="Menjaga jadwal tidur teratur membantu pemulihan energi harian.",
                    verification_status="verified",
                    score=0.9,
                ),
            ),
            has_primary_dalil=False,
            has_health_evidence=True,
            suppressed_for_safety=False,
            provenance_sources=("article.tidur-dan-energi-harian",),
        )
        partial_report = map_claims_to_evidence(
            "Menjaga jadwal tidur teratur membantu energi harian.\nTambahan suplemen eksotik tidak wajib.",
            health_bundle,
        )
        mod_res = assess_answer_uncertainty(health_intent, health_bundle, partial_report)
        self.assertEqual(mod_res.level, "moderate")
        self.assertTrue(mod_res.should_abstain_or_qualify)

        conflict_high = assess_answer_uncertainty(
            health_intent,
            health_bundle,
            ClaimMappingReport((), 1.0, (), False),
            conflict_report=ConflictReport(
                conflicts=(
                    SourceConflict("text_mismatch", "blocking", "1:1", "Mismatch", ("a", "b")),
                ),
                has_blocking_conflicts=True,
                checked_items=2,
            ),
        )
        self.assertEqual(conflict_high.level, "high")

        clean_report = map_claims_to_evidence(
            "Menjaga jadwal tidur teratur membantu pemulihan energi harian.",
            health_bundle,
        )
        low_res = assess_answer_uncertainty(health_intent, health_bundle, clean_report)
        self.assertEqual(low_res.level, "low")
        self.assertFalse(low_res.should_abstain_or_qualify)


if __name__ == "__main__":
    unittest.main()
