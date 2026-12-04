"""Tests for VitaNusa hybrid retrieval and knowledge context grounding (T035)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.knowledge import (  # noqa: E402
    HybridKnowledgeIndex,
    SourceMetadata,
    build_knowledge_chunk,
    build_vitanusa_knowledge_index,
)
from app.knowledge_base import (  # noqa: E402
    LOW_CONFIDENCE_NOTE,
    build_knowledge_context,
    retrieve_knowledge,
)


def _chunk(
    source_id: str,
    title: str,
    text: str,
    *,
    status: str = "verified",
    tags: tuple[str, ...] = (),
) -> object:
    verified_by = "Editor VitaNusa" if status in {"verified", "reviewed"} else None
    meta = SourceMetadata(
        source_id=source_id,
        title=title,
        author_or_org="Tim Edukasi VitaNusa AI",
        category="health_education",
        verification_status=status,
        verified_by=verified_by,
        tags=tags,
    )
    return build_knowledge_chunk(meta, text, section_path=(title,), tags=tags)


class HybridRetrievalTests(unittest.TestCase):
    def test_hybrid_bm25_and_subword_trigram_matching(self) -> None:
        chunks = (
            _chunk(
                "art.sleep",
                "Tidur Berkualitas",
                "Menjaga jam tidur teratur membantu pemulihan energi tubuh harian.",
                tags=("tidur", "energi"),
            ),
            _chunk(
                "art.digest",
                "Kesehatan Pencernaan",
                "Asupan serat dari sayuran mendukung kelancaran sistem pencernaan manusia.",
                tags=("pencernaan", "serat"),
            ),
        )
        index = HybridKnowledgeIndex(chunks)

        exact_hits = index.search("jam tidur energi tubuh", top_k=2)
        self.assertGreaterEqual(len(exact_hits), 1)
        self.assertEqual(exact_hits[0].chunk.provenance.source_id, "art.sleep")
        self.assertGreater(exact_hits[0].lexical_score, 0.0)

        # Typo / affix should still surface via char-trigram vector similarity
        fuzzy_hits = index.search("penceranaan serat sayuran", top_k=2)
        self.assertGreaterEqual(len(fuzzy_hits), 1)
        self.assertEqual(fuzzy_hits[0].chunk.provenance.source_id, "art.digest")
        self.assertGreater(fuzzy_hits[0].vector_score, 0.0)

    def test_metadata_filters_and_deprecated_exclusion_and_tiebreak(self) -> None:
        shared_text = "Minum air putih secara teratur menjaga hidrasi tubuh sepanjang hari."
        chunks = (
            _chunk("src.dep", "Sumber Lama", shared_text, status="deprecated", tags=("hidrasi",)),
            _chunk("src.unv", "Sumber Draf", shared_text, status="unverified", tags=("hidrasi",)),
            _chunk("src.ver", "Sumber Terkurasi", shared_text, status="verified", tags=("hidrasi",)),
        )
        index = HybridKnowledgeIndex(chunks)

        default_hits = index.search("hidrasi air putih", top_k=5)
        default_ids = [h.chunk.provenance.source_id for h in default_hits]
        self.assertNotIn("src.dep", default_ids)
        self.assertEqual(default_ids[0], "src.ver")

        verified_only = index.search(
            "hidrasi air putih",
            verification_statuses=("verified",),
            tags=("hidrasi",),
            source_ids=("src.ver",),
        )
        self.assertEqual(len(verified_only), 1)
        self.assertEqual(verified_only[0].chunk.provenance.source_id, "src.ver")

    def test_empty_query_returns_empty_tuple(self) -> None:
        index = build_vitanusa_knowledge_index(REPO_ROOT / "articles")
        self.assertEqual(index.search(""), ())
        self.assertEqual(index.search("   "), ())
        self.assertEqual(index.search("!!!"), ())

    def test_build_knowledge_context_cites_verified_articles_and_preserves_greeting(self) -> None:
        ctx = build_knowledge_context("health_general", "bagaimana menjaga tidur dan energi harian?")
        self.assertIsNotNone(ctx)
        self.assertIn("[Rujukan:", ctx)
        self.assertIn("Tidur dan Energi Harian", ctx)

        self.assertEqual(retrieve_knowledge("greeting", "halo"), ())
        greeting_ctx = build_knowledge_context("greeting", "halo")
        self.assertEqual(greeting_ctx, LOW_CONFIDENCE_NOTE)


if __name__ == "__main__":
    unittest.main()
