"""Tests for VitaNusa structured Markdown and HTML chunking (T034)."""

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.knowledge import (  # noqa: E402
    SKIP_ARTICLE_FILES,
    SourceMetadata,
    chunk_html_article,
    chunk_markdown,
    extract_html_title,
    ingest_vitanusa_articles,
)


def _sample_source(source_id: str = "article.sample", title: str = "Panduan Tidur") -> SourceMetadata:
    return SourceMetadata(
        source_id=source_id,
        title=title,
        author_or_org="Tim Edukasi VitaNusa AI",
        category="health_education",
        verification_status="verified",
        verified_by="Kurasi Editorial VitaNusa AI",
    )


class StructuredChunkingTests(unittest.TestCase):
    def test_markdown_heading_hierarchy_and_max_chunk_chars(self) -> None:
        md = (
            "# Tidur Sehat\n"
            "Pengantar umum tentang tidur.\n\n"
            "## Jadwal Konsisten\n"
            "Bangun dan tidur di jam yang sama membantu ritme sirkadian bekerja stabil setiap hari. "
            "Kurangi layar gawai 45 menit sebelum tidur malam agar hormon melatonin meningkat alami. "
            "Pastikan ruangan cukup redup dan sejuk untuk kenyamanan istirahat.\n\n"
            "### Aktivitas Malam\n"
            "Minum air putih secukupnya dan hindari kafein sore hari.\n"
        )
        chunks = chunk_markdown(_sample_source(), md, max_chunk_chars=140, overlap_chars=20)
        self.assertGreaterEqual(len(chunks), 4)
        self.assertEqual(chunks[0].provenance.section_path, ("Tidur Sehat",))
        self.assertTrue(
            any(c.provenance.section_path == ("Tidur Sehat", "Jadwal Konsisten") for c in chunks)
        )
        self.assertTrue(
            any(
                c.provenance.section_path == ("Tidur Sehat", "Jadwal Konsisten", "Aktivitas Malam")
                for c in chunks
            )
        )
        for idx, chunk in enumerate(chunks):
            self.assertEqual(chunk.provenance.chunk_index, idx)
            self.assertLessEqual(len(chunk.text), 140)
            self.assertGreater(chunk.provenance.char_end, chunk.provenance.char_start)

    def test_html_article_parser_ignores_chrome_and_tracks_sections(self) -> None:
        html_doc = """
        <!doctype html>
        <html lang="id">
        <head><title>Judul Cadangan</title></head>
        <body>
          <nav><a href="/">Menu Navigasi</a></nav>
          <article class="vitanusa-article">
            <h1>Pola Makan Seimbang</h1>
            <p>Awali hari dengan sarapan bergizi dan air putih.</p>
            <h2>Serat Harian</h2>
            <ul>
              <li>Sayur hijau setiap makan utama.</li>
              <li>Buah segar utuh sebagai selingan.</li>
            </ul>
            <footer><a href="/articles/">Kembali ke Daftar</a></footer>
          </article>
          <script>console.log("ignore_me");</script>
        </body>
        </html>
        """
        self.assertEqual(extract_html_title(html_doc), "Pola Makan Seimbang")
        chunks = chunk_html_article(_sample_source(title="Pola Makan Seimbang"), html_doc, max_chunk_chars=300)
        self.assertGreaterEqual(len(chunks), 2)
        combined = "\n".join(c.text for c in chunks)
        self.assertNotIn("Menu Navigasi", combined)
        self.assertNotIn("Kembali ke Daftar", combined)
        self.assertNotIn("ignore_me", combined)
        self.assertIn("Sayur hijau", combined)
        self.assertEqual(chunks[0].provenance.section_path, ("Pola Makan Seimbang",))
        self.assertEqual(chunks[-1].provenance.section_path, ("Pola Makan Seimbang", "Serat Harian"))

    def test_ingest_real_vitanusa_articles_directory(self) -> None:
        articles_dir = REPO_ROOT / "articles"
        chunks = ingest_vitanusa_articles(articles_dir, max_chunk_chars=650)
        self.assertGreater(len(chunks), 10)
        titles = {c.provenance.source_title for c in chunks}
        source_ids = {c.provenance.source_id for c in chunks}
        self.assertIn("Tidur dan Energi Harian", titles)
        for skipped in SKIP_ARTICLE_FILES:
            slug = Path(skipped).stem
            self.assertNotIn(f"article.{slug}", source_ids)
        for chunk in chunks:
            self.assertEqual(chunk.provenance.verification_status, "verified")
            self.assertLessEqual(len(chunk.text), 650)
            self.assertTrue(chunk.provenance.local_path.startswith("articles/"))


if __name__ == "__main__":
    unittest.main()
