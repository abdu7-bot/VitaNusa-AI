"""End-to-end citation, provenance, and epistemic verification regression suite (T072)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.islamic import (  # noqa: E402
    ScholarlyClaim,
    classify_scholarly_positions,
    resolve_tafsir_metadata,
    run_conflict_detection,
    separate_verse_layers,
)
from tests.corpus_test_helpers import open_local_corpus_or_skip  # noqa: E402
from app.knowledge import (  # noqa: E402
    SourceMetadata,
    build_knowledge_chunk,
    compute_content_sha256,
    deduplicate_chunks,
    get_default_vitanusa_index,
    ingest_vitanusa_articles,
)
from app.verification import (  # noqa: E402
    LabeledAnswerSection,
    assess_answer_uncertainty,
    classify_verified_intent,
    generate_citation_first_answer,
    map_claims_to_evidence,
    retrieve_verified_evidence,
    review_answer_before_release,
    validate_and_format_epistemic_sections,
)


class CitationProvenanceRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = open_local_corpus_or_skip(BACKEND_DIR / "data" / "islamic")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.corpus.close()

    def test_knowledge_provenance_sha256_and_dedup_chain(self) -> None:
        text = "Tidur cukup dan jadwal konsisten menjaga pemulihan energi tubuh."
        verified_src = SourceMetadata(
            source_id="src.verified.sleep",
            title="Panduan Tidur Terverifikasi",
            author_or_org="Tim Edukasi VitaNusa AI",
            category="health_education",
            verification_status="verified",
            verified_by="Kurasi Editorial",
            content_sha256=compute_content_sha256(text),
        )
        draft_src = SourceMetadata(
            source_id="src.draft.sleep",
            title="Draf Tidur",
            author_or_org="Kontributor",
            category="health_education",
            verification_status="unverified",
            content_sha256=compute_content_sha256(text),
        )
        dedup = deduplicate_chunks(
            [
                build_knowledge_chunk(draft_src, text),
                build_knowledge_chunk(verified_src, text),
            ]
        )
        self.assertEqual(len(dedup.kept), 1)
        self.assertEqual(dedup.kept[0].provenance.source_id, "src.verified.sleep")
        self.assertEqual(dedup.kept[0].provenance.chunk_sha256, compute_content_sha256(text))

        article_chunks = ingest_vitanusa_articles(REPO_ROOT / "articles")
        self.assertGreater(len(article_chunks), 10)
        index = get_default_vitanusa_index()
        hits = index.search("tidur dan energi harian", top_k=3)
        self.assertGreaterEqual(len(hits), 1)
        self.assertTrue(hits[0].chunk.provenance.source_id)

    def test_islamic_and_answer_verification_citation_pipeline_end_to_end(self) -> None:
        verse = self.corpus.get_verse(2, 168)
        assert verse is not None
        separated = separate_verse_layers(verse)
        self.assertEqual(separated.reference_key, "2:168")
        self.assertFalse(separated.translations[0].is_primary_revelation)

        tafsir = resolve_tafsir_metadata("tafsir_ibn_kathir")
        self.assertIsNotNone(tafsir)
        assert tafsir is not None
        self.assertEqual(tafsir.methodology, "bil_matsur")

        bundle = classify_scholarly_positions(
            "makanan_halal_thayyib",
            [
                ScholarlyClaim(
                    topic_slug="makanan_halal_thayyib",
                    epistemic_level="ijma",
                    summary="Umat bersepakat wajibnya mengonsumsi makanan halal.",
                    scholar_or_madhhab="Konsensus Ulama",
                    citation_ref="Tafsir Ibn Katsir QS 2:168",
                )
            ],
        )
        self.assertEqual(bundle.dominant_level, "ijma")
        self.assertFalse(run_conflict_detection(verses=[verse]).has_blocking_conflicts)

        question = "Jelaskan QS 2:168 tentang makanan yang baik!"
        intent = classify_verified_intent(question)
        ev = retrieve_verified_evidence(question, intent, corpus=self.corpus)
        self.assertTrue(ev.has_primary_dalil)
        self.assertIn("tanzil-uthmani", ev.provenance_sources)

        draft = generate_citation_first_answer(question, intent, ev)
        self.assertTrue(draft.grounded)
        claim_rep = map_claims_to_evidence(draft.answer_markdown, ev)
        uncertainty = assess_answer_uncertainty(intent, ev, claim_rep)
        self.assertIn(uncertainty.level, {"low", "moderate"})

        sections_rep = validate_and_format_epistemic_sections(
            [
                LabeledAnswerSection(
                    layer="dalil",
                    title="QS. Al-Baqarah (2:168)",
                    content=separated.primary_arabic.arabic_text,
                    citations=(f"QS. {verse.surah_name_latin} (2:168)",),
                ),
                LabeledAnswerSection(
                    layer="scholarly_opinion",
                    title=tafsir.book_title,
                    content="Konsumsi pangan yang halal sekaligus baik (thayyib).",
                    citations=(f"{tafsir.book_title}, {tafsir.scholar_name}",),
                ),
            ]
        )
        self.assertTrue(sections_rep.valid)

        gate = review_answer_before_release(question, draft.answer_markdown, corpus=self.corpus)
        self.assertTrue(gate.approved)
        self.assertIn(gate.action, {"release", "qualify"})


if __name__ == "__main__":
    unittest.main()
