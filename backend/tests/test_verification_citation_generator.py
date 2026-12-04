"""Tests for citation-first answer generation (T063)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.verification import (  # noqa: E402
    CitationFirstAnswer,
    EvidenceBundle,
    VerifiedEvidenceItem,
    classify_verified_intent,
    generate_citation_first_answer,
)


class VerificationCitationGeneratorTests(unittest.TestCase):
    def test_citation_first_places_sources_before_synthesis(self) -> None:
        intent = classify_verified_intent("Bagaimana menjaga tidur dan energi harian?")
        bundle = EvidenceBundle(
            items=(
                VerifiedEvidenceItem(
                    evidence_id="art-1",
                    evidence_type="health_article",
                    source_id="article.tidur-dan-energi-harian",
                    citation_label="Tidur dan Energi Harian",
                    text="Jadwal tidur teratur membantu pemulihan energi harian.",
                    verification_status="verified",
                    score=0.9,
                ),
            ),
            has_primary_dalil=False,
            has_health_evidence=True,
            suppressed_for_safety=False,
            provenance_sources=("article.tidur-dan-energi-harian",),
        )
        ans = generate_citation_first_answer(
            "Bagaimana menjaga tidur dan energi harian?",
            intent,
            bundle,
        )
        self.assertIsInstance(ans, CitationFirstAnswer)
        self.assertTrue(ans.grounded)
        self.assertEqual(ans.used_evidence_ids, ("art-1",))
        pos_src = ans.answer_markdown.index("### Sumber Terverifikasi")
        pos_syn = ans.answer_markdown.index("### Ringkasan Edukasi")
        self.assertLess(pos_src, pos_syn)
        self.assertIn("[1]", ans.answer_markdown)

    def test_emergency_and_empty_evidence_fallbacks(self) -> None:
        emg_intent = classify_verified_intent("nyeri dada hebat sesak napas")
        emg_bundle = EvidenceBundle((), False, False, True, ())
        emg_ans = generate_citation_first_answer("nyeri dada hebat", emg_intent, emg_bundle)
        self.assertTrue(emg_ans.grounded)
        self.assertEqual(emg_ans.citations, ())
        self.assertIn("IGD", emg_ans.answer_markdown)

        empty_intent = classify_verified_intent("Apa dalil khilafiyah topik x?")
        empty_bundle = EvidenceBundle((), False, False, False, ())
        empty_ans = generate_citation_first_answer("Apa dalil khilafiyah topik x?", empty_intent, empty_bundle)
        self.assertFalse(empty_ans.grounded)
        self.assertIn("Belum tersedia rujukan terverifikasi", empty_ans.answer_markdown)


if __name__ == "__main__":
    unittest.main()
