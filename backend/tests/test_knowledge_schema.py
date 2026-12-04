from __future__ import annotations

import unittest

from app.knowledge import (
    SourceMetadata,
    VALID_SOURCE_CATEGORIES,
    VALID_VERIFICATION_STATUSES,
    compute_content_sha256,
)


class KnowledgeSourceSchemaTests(unittest.TestCase):
    def test_valid_verified_source_roundtrip(self) -> None:
        digest = compute_content_sha256("Tidur cukup mendukung energi harian.")
        meta = SourceMetadata(
            source_id="article.tidur-energi",
            title="Tidur dan Energi Harian",
            author_or_org="Tim Edukasi VitaNusa",
            category="health_education",
            source_url="https://vitanusa.example/articles/tidur",
            local_path="articles/tidur-dan-energi-harian.html",
            verification_status="verified",
            verified_by="Pemilik Repository VitaNusa",
            content_sha256=digest,
            tags=("Tidur", "Energi"),
        )
        restored = SourceMetadata.from_dict(meta.to_dict())
        self.assertEqual(restored, meta)
        self.assertEqual(restored.tags, ("tidur", "energi"))
        self.assertIn(restored.category, VALID_SOURCE_CATEGORIES)
        self.assertIn(restored.verification_status, VALID_VERIFICATION_STATUSES)

    def test_rejects_verified_without_reviewer_and_invalid_fields(self) -> None:
        with self.assertRaises(ValueError):
            SourceMetadata(
                source_id="missing.reviewer",
                title="Judul",
                author_or_org="Org",
                category="health_education",
                verification_status="verified",
            )

        for bad_id in ("", "BadUpper", "../traversal", "has space"):
            with self.subTest(bad_id=bad_id):
                with self.assertRaises(ValueError):
                    SourceMetadata(
                        source_id=bad_id,
                        title="Judul",
                        author_or_org="Org",
                        category="health_education",
                    )

        with self.assertRaises(ValueError):
            SourceMetadata(
                source_id="bad.cat",
                title="Judul",
                author_or_org="Org",
                category="unknown_category",
            )

        with self.assertRaises(ValueError):
            SourceMetadata(
                source_id="bad.sha",
                title="Judul",
                author_or_org="Org",
                category="health_education",
                content_sha256="not-a-sha256",
            )

    def test_rejects_unsafe_url_schemes(self) -> None:
        for bad_url in (
            "javascript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
            "vbscript:msgbox(1)",
            "file:///etc/passwd",
            "ftp://example.com/file",
        ):
            with self.subTest(bad_url=bad_url):
                with self.assertRaises(ValueError):
                    SourceMetadata(
                        source_id="unsafe.url",
                        title="Judul",
                        author_or_org="Org",
                        category="health_education",
                        source_url=bad_url,
                    )


if __name__ == "__main__":
    unittest.main()
