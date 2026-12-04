"""Unit and regression tests for local semantic embeddings and vector cache (T084)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.knowledge import (
    HybridKnowledgeIndex,
    LocalEmbeddingConfig,
    OllamaEmbeddingClient,
    SQLiteEmbeddingCache,
    SourceMetadata,
    build_knowledge_chunk,
    cosine_similarity,
)


def _sample_chunk(source_id: str, title: str, text: str):
    meta = SourceMetadata(
        source_id=source_id,
        title=title,
        author_or_org="VitaNusa Editorial",
        category="health_education",
        language="id",
        verification_status="verified",
        verified_by="Reviewer",
    )
    return build_knowledge_chunk(
        source=meta,
        text=text,
        section_path=("Inti",),
        chunk_index=0,
        tags=("test",),
    )


class KnowledgeEmbeddingsTests(unittest.TestCase):
    """Verify cosine similarity, SQLite persistence, offline fallback, and dense blending."""

    def test_cosine_similarity_handles_identical_orthogonal_and_invalid_vectors(self) -> None:
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [1.0, 0.0]), 1.0, places=6)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0, places=6)
        self.assertEqual(cosine_similarity([], []), 0.0)
        self.assertEqual(cosine_similarity([1.0, 2.0], [1.0]), 0.0)
        self.assertEqual(cosine_similarity([0.0, 0.0], [1.0, 2.0]), 0.0)

    def test_sqlite_embedding_cache_persists_across_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "vectors.sqlite"
            with SQLiteEmbeddingCache(db_path) as cache:
                cache.put("nomic-embed-text", "sha-abc", [0.25, 0.75, 0.5])
                self.assertEqual(cache.stats()["entries"], 1)

            with SQLiteEmbeddingCache(db_path) as reopened:
                restored = reopened.get("nomic-embed-text", "sha-abc")
                self.assertIsNotNone(restored)
                self.assertEqual(len(restored), 3)
                self.assertAlmostEqual(restored[1], 0.75, places=6)
                self.assertIsNone(reopened.get("nomic-embed-text", "missing-sha"))

    def test_ollama_client_is_fail_safe_when_disabled_or_offline(self) -> None:
        disabled_client = OllamaEmbeddingClient(LocalEmbeddingConfig(enabled=False))
        self.assertIsNone(disabled_client.embed_text("hidrasi sehat"))

        offline_client = OllamaEmbeddingClient(
            LocalEmbeddingConfig(enabled=True, base_url="http://127.0.0.1:19999", timeout_seconds=0.2)
        )
        self.assertIsNone(offline_client.embed_text("hidrasi sehat"))

    def test_hybrid_index_blends_dense_semantic_vectors_with_cache_hit(self) -> None:
        sleep_chunk = _sample_chunk(
            "edu.sleep",
            "Istirahat Malam Berkualitas",
            "Mengurangi paparan layar membantu tubuh beristirahat lelap.",
        )
        tea_chunk = _sample_chunk(
            "edu.tea",
            "Seduhan Daun Mint",
            "Teh herbal hangat menenangkan perut sesudah makan malam.",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = SQLiteEmbeddingCache(Path(tmpdir) / "cache.sqlite")
            cache.put("nomic-embed-text", sleep_chunk.provenance.chunk_sha256, [1.0, 0.0, 0.0])
            cache.put("nomic-embed-text", tea_chunk.provenance.chunk_sha256, [0.0, 1.0, 0.0])

            class _FakeHttpResponse:
                def __init__(self, payload: bytes) -> None:
                    self._payload = payload

                def read(self) -> bytes:
                    return self._payload

                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc_val, exc_tb) -> None:
                    return None

            client = OllamaEmbeddingClient(LocalEmbeddingConfig(enabled=True, model="nomic-embed-text"))
            index = HybridKnowledgeIndex(
                [tea_chunk, sleep_chunk],
                embedding_client=client,
                embedding_cache=cache,
                dense_weight=0.5,
            )

            # Synonym query ("insomnia kronis") has zero lexical/trigram overlap with "istirahat lelap",
            # so dense semantic vector breaks the tie cleanly when Ollama embeds the query.
            payload = json.dumps({"embedding": [0.98, 0.05, 0.0]}).encode("utf-8")
            with patch("urllib.request.urlopen", return_value=_FakeHttpResponse(payload)):
                hits = index.search("insomnia kronis", top_k=2, min_score=0.05)

            cache.close()
            self.assertGreaterEqual(len(hits), 1)
            self.assertEqual(hits[0].chunk.provenance.source_id, "edu.sleep")
            self.assertGreater(hits[0].dense_score, 0.9)

    def test_hybrid_index_circuit_breaker_stops_after_consecutive_failures(self) -> None:
        chunks = [
            _sample_chunk(f"edu.topic{i}", f"Topik {i}", f"Hidrasi air putih topik {i}")
            for i in range(5)
        ]
        client = OllamaEmbeddingClient(LocalEmbeddingConfig(enabled=True, model="nomic-embed-text"))
        index = HybridKnowledgeIndex(chunks, embedding_client=client, embedding_cache=None)

        call_count = 0

        def fake_embed(text: str):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return (1.0, 0.0)
            return None

        with patch.object(client, "embed_text", side_effect=fake_embed):
            hits = index.search("hidrasi air putih", top_k=3, min_score=0.05)

        self.assertEqual(call_count, 3)  # 1 query + 2 failed chunk embeds -> circuit open
        self.assertGreaterEqual(len(hits), 1)


if __name__ == "__main__":
    unittest.main()
