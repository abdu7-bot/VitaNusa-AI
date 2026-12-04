"""Tests for separating dalil, scholarly opinion, analysis, and inference (T064)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.verification import (  # noqa: E402
    LabeledAnswerSection,
    validate_and_format_epistemic_sections,
)


class VerificationEpistemicLabelsTests(unittest.TestCase):
    def test_valid_four_layer_answer_formats_with_distinct_headers(self) -> None:
        sections = [
            LabeledAnswerSection(
                layer="dalil",
                title="QS. Al-Baqarah (2:168)",
                content="يَا أَيُّهَا النَّاسُ كُلُوا مِمَّا فِي الْأَرْضِ حَلَالًا طَيِّبًا",
                citations=("QS. Al-Baqarah 2:168 (Tanzil Uthmani)",),
            ),
            LabeledAnswerSection(
                layer="scholarly_opinion",
                title="Penjelasan Ibn Katsir",
                content="Ayat ini memerintahkan mengonsumsi makanan halal sekaligus baik bagi tubuh.",
                citations=("Tafsir al-Qur'an al-'Azhim, QS 2:168",),
            ),
            LabeledAnswerSection(
                layer="analysis",
                title="Tinjauan Kesehatan Umum",
                content="Pangan yang higienis dan bergizi seimbang mendukung kesehatan pencernaan.",
            ),
            LabeledAnswerSection(
                layer="inference",
                title="Refleksi Praktis",
                content="Pemilihan bahan pangan utuh selaras dengan sikap kehati-hatian amanah.",
            ),
        ]
        report = validate_and_format_epistemic_sections(sections)
        self.assertTrue(report.valid)
        self.assertEqual(report.violations, ())
        self.assertIn("[Dalil Primer]", report.formatted_markdown)
        self.assertIn("[Pendapat Ulama / Tafsir]", report.formatted_markdown)
        self.assertIn("[Analisis Edukatif]", report.formatted_markdown)
        self.assertIn("[Inferensi / Refleksi Kontekstual]", report.formatted_markdown)

    def test_rejects_uncited_or_speculative_dalil_and_uncited_opinion(self) -> None:
        bad = [
            LabeledAnswerSection(
                layer="dalil",
                title="Klaim Dalil",
                content="Mungkin ayat ini berarti demikian menurut saya.",
                citations=(),
            ),
            LabeledAnswerSection(
                layer="scholarly_opinion",
                title="Pendapat Tanpa Kitab",
                content="Sebagian ulama berpendapat demikian.",
                citations=(),
            ),
        ]
        report = validate_and_format_epistemic_sections(bad)
        self.assertFalse(report.valid)
        self.assertGreaterEqual(len(report.violations), 3)
        self.assertEqual(report.formatted_markdown, "")


if __name__ == "__main__":
    unittest.main()
