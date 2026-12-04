from __future__ import annotations

import unittest

from app.knowledge import (
    SourceMetadata,
    build_knowledge_chunk,
    deduplicate_chunks,
    jaccard_similarity,
    normalize_for_dedup,
    token_shingles,
)


def _source(source_id: str, status: str) -> SourceMetadata:
    return SourceMetadata(
        source_id=source_id,
        title=f"Source {source_id}",
        author_or_org="VitaNusa",
        category="health_education",
        verification_status=status,
        verified_by="Pemilik Repository VitaNusa" if status == "verified" else None,
    )


class KnowledgeDeduplicationTests(unittest.TestCase):
    def test_exact_normalized_dedup_prefers_higher_verification_rank(self) -> None:
        unverified = _source("src.unverified", "unverified")
        verified = _source("src.verified", "verified")

        c1 = build_knowledge_chunk(unverified, "Tidur cukup menjaga daya tahan tubuh!")
        c2 = build_knowledge_chunk(verified, "  tidur   cukup menjaga daya tahan tubuh ")

        result = deduplicate_chunks([c1, c2])
        self.assertEqual(len(result.kept), 1)
        self.assertEqual(result.kept[0].chunk_id, c2.chunk_id)
        self.assertEqual(len(result.duplicates), 1)
        self.assertEqual(result.duplicates[0].reason, "exact_normalized")
        self.assertEqual(result.duplicates[0].dropped_chunk_id, c1.chunk_id)

    def test_near_duplicate_and_distinct_chunks(self) -> None:
        verified = _source("src.verified", "verified")
        base_text = "Minum air putih secukupnya setiap hari membantu menjaga hidrasi tubuh tetap optimal."
        near_text = "Minum air putih secukupnya setiap hari membantu menjaga hidrasi tubuh tetap sehat optimal."
        other_text = "Pemeriksaan dokter penting bila keluhan demam berlangsung lebih dari tiga hari."

        c_base = build_knowledge_chunk(verified, base_text, chunk_index=0)
        c_near = build_knowledge_chunk(verified, near_text, chunk_index=1)
        c_other = build_knowledge_chunk(verified, other_text, chunk_index=2)

        sim = jaccard_similarity(token_shingles(base_text, 3), token_shingles(near_text, 3))
        self.assertGreaterEqual(sim, 0.65)

        result = deduplicate_chunks([c_base, c_near, c_other], near_duplicate_threshold=0.65)
        self.assertEqual([c.chunk_id for c in result.kept], [c_base.chunk_id, c_other.chunk_id])
        self.assertEqual(len(result.duplicates), 1)
        self.assertEqual(result.duplicates[0].reason, "near_duplicate")

    def test_normalization_and_invalid_threshold(self) -> None:
        self.assertEqual(normalize_for_dedup("  Halo,   Dunia!! "), "halo dunia")
        with self.assertRaises(ValueError):
            deduplicate_chunks([], near_duplicate_threshold=0.0)


if __name__ == "__main__":
    unittest.main()
