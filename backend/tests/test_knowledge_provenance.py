from __future__ import annotations

import unittest

from app.knowledge import (
    ChunkProvenance,
    KnowledgeChunk,
    SourceMetadata,
    build_knowledge_chunk,
    compute_content_sha256,
)


class KnowledgeChunkProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        body = "Tidur yang teratur mendukung pemulihan energi harian."
        self.source = SourceMetadata(
            source_id="article.tidur-energi",
            title="Tidur dan Energi Harian",
            author_or_org="Tim Edukasi VitaNusa",
            category="health_education",
            local_path="articles/tidur-dan-energi-harian.html",
            verification_status="verified",
            verified_by="Pemilik Repository VitaNusa",
            content_sha256=compute_content_sha256(body),
            tags=("tidur",),
        )

    def test_build_chunk_deterministic_id_citation_and_roundtrip(self) -> None:
        chunk = build_knowledge_chunk(
            self.source,
            "Tidur yang teratur mendukung pemulihan energi harian.",
            section_path=("Pola Tidur", "Kebiasaan Malam"),
            chunk_index=0,
            tags=("energi",),
        )
        self.assertTrue(chunk.chunk_id.startswith("article.tidur-energi#0:"))
        self.assertEqual(
            chunk.provenance.citation_label,
            "Tidur dan Energi Harian — Pola Tidur > Kebiasaan Malam",
        )
        self.assertEqual(chunk.tags, ("tidur", "energi"))
        self.assertTrue(chunk.verify_integrity())

        restored = KnowledgeChunk.from_dict(chunk.to_dict())
        self.assertEqual(restored, chunk)

    def test_rejects_tampered_text_and_invalid_span(self) -> None:
        chunk = build_knowledge_chunk(self.source, "Teks asli terverifikasi.", chunk_index=1)
        with self.assertRaises(ValueError):
            KnowledgeChunk(
                chunk_id=chunk.chunk_id,
                text="Teks sudah diubah diam-diam.",
                provenance=chunk.provenance,
            )

        with self.assertRaises(ValueError):
            ChunkProvenance(
                source_id=self.source.source_id,
                source_title=self.source.title,
                author_or_org=self.source.author_or_org,
                section_path=(),
                chunk_index=0,
                char_start=10,
                char_end=5,
                source_sha256="",
                chunk_sha256=compute_content_sha256("abc"),
                verification_status="verified",
            )


if __name__ == "__main__":
    unittest.main()
