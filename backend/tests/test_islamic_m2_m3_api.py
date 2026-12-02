from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.islamic import IslamicCorpus, compute_file_sha256, compute_verse_sha256
from app.llm.config import LocalLlmConfig, ProviderRuntimeConfig
from app.llm.guard import AllowedDalilBundle, validate_llm_response
from app.llm.models import LlmResponse
from app.main import ASK_RATE_LIMITER, ISLAMIC_RATE_LIMITER, app

SYNTHETIC_ARABIC_1 = "تجربة نص عربي موثق للاية الاولى"
SYNTHETIC_ARABIC_2 = "تجربة نص عربي موثق للاية الثانية"
SYNTHETIC_HADITH_SHAHIH = "تجربة متن حديث صحيح موثق"
SYNTHETIC_HADITH_DHAIF = "تجربة متن حديث ضعيف"
SYNTHETIC_HADITH_DRAFT = "تجربة متن حديث مسودة"

DDL_M1_M2_M3 = """
CREATE TABLE sources_manifest (
    source_id       TEXT PRIMARY KEY,
    category        TEXT NOT NULL,
    title           TEXT NOT NULL,
    author_or_org   TEXT NOT NULL,
    edition_version TEXT NOT NULL,
    license         TEXT NOT NULL,
    license_notes   TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    sha256          TEXT NOT NULL,
    verified_by     TEXT NOT NULL,
    verified_at     TEXT NOT NULL,
    status          TEXT NOT NULL
);

CREATE TABLE surahs (
    surah_number     INTEGER PRIMARY KEY,
    name_arabic      TEXT NOT NULL,
    name_latin       TEXT NOT NULL,
    name_id          TEXT NOT NULL,
    revelation_place TEXT NOT NULL,
    ayah_count       INTEGER NOT NULL
);

CREATE TABLE quran_verses (
    surah_number           INTEGER NOT NULL,
    ayah_number            INTEGER NOT NULL,
    text_uthmani           TEXT NOT NULL,
    text_imlaei_normalized TEXT NOT NULL,
    source_id              TEXT NOT NULL,
    verse_sha256           TEXT NOT NULL,
    PRIMARY KEY (surah_number, ayah_number)
);

CREATE TABLE quran_translations (
    surah_number     INTEGER NOT NULL,
    ayah_number      INTEGER NOT NULL,
    lang             TEXT NOT NULL,
    translator_id    TEXT NOT NULL,
    translation_text TEXT NOT NULL,
    footnote         TEXT,
    source_id        TEXT NOT NULL,
    PRIMARY KEY (surah_number, ayah_number, lang, translator_id)
);

CREATE TABLE quran_word_morphology (
    surah_number    INTEGER NOT NULL,
    ayah_number     INTEGER NOT NULL,
    word_position   INTEGER NOT NULL,
    surface_arabic  TEXT NOT NULL,
    lemma           TEXT,
    root_arabic     TEXT,
    pos_tag         TEXT NOT NULL,
    morphology_json TEXT NOT NULL,
    syntax_role     TEXT,
    gloss_id        TEXT,
    gloss_en        TEXT,
    source_id       TEXT NOT NULL,
    PRIMARY KEY (surah_number, ayah_number, word_position)
);

CREATE TABLE tafsir_entries (
    entry_id      TEXT PRIMARY KEY,
    surah_number  INTEGER NOT NULL,
    ayah_start    INTEGER NOT NULL,
    ayah_end      INTEGER NOT NULL,
    book_title    TEXT NOT NULL,
    scholar_name  TEXT NOT NULL,
    entry_type    TEXT NOT NULL,
    content_text  TEXT NOT NULL,
    lang          TEXT NOT NULL,
    source_id     TEXT NOT NULL,
    review_status TEXT NOT NULL,
    verified_by   TEXT,
    verified_at   TEXT
);

CREATE TABLE hadiths (
    hadith_id      TEXT PRIMARY KEY,
    collection     TEXT NOT NULL,
    book_name      TEXT,
    hadith_number  TEXT NOT NULL,
    matan_arabic   TEXT NOT NULL,
    sanad_summary  TEXT,
    translation_id TEXT NOT NULL,
    grade          TEXT NOT NULL,
    grader_source  TEXT NOT NULL,
    takhrij_notes  TEXT,
    source_id      TEXT NOT NULL,
    review_status  TEXT NOT NULL,
    verified_by    TEXT,
    verified_at    TEXT
);

CREATE TABLE scholarly_positions (
    position_id        TEXT PRIMARY KEY,
    topic_slug         TEXT NOT NULL,
    classification     TEXT NOT NULL,
    summary            TEXT NOT NULL,
    scholar_or_madhhab TEXT NOT NULL,
    citation_ref       TEXT NOT NULL,
    review_status      TEXT NOT NULL,
    verified_by        TEXT,
    verified_at        TEXT
);

CREATE VIRTUAL TABLE quran_translations_fts USING fts5(
    surah_number UNINDEXED,
    ayah_number UNINDEXED,
    lang UNINDEXED,
    translator_id UNINDEXED,
    translation_text
);

CREATE VIRTUAL TABLE hadiths_fts USING fts5(
    hadith_id UNINDEXED,
    collection UNINDEXED,
    hadith_number UNINDEXED,
    translation_id
);
"""


def _build_full_test_corpus(root: Path) -> Path:
    db_path = root / "islamic_core.sqlite"
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(DDL_M1_M2_M3)
        sources = [
            ("tanzil-test", "quran_text", "Tanzil Test", "Tanzil", "1.0", "Verbatim", "Notes", "https://tanzil.net", "0000"),
            ("kemenag-test", "quran_translation", "Kemenag Test", "Kemenag", "1.0", "Attribution", "Notes", "https://tanzil.net", "1111"),
            ("qac-test", "morphology", "QAC Test", "Kais Dukes", "0.4", "GNU GPL", "Notes", "http://corpus.quran.com", "2222"),
            ("tafsir-test", "tafsir", "Tafsir Test", "Ulama", "1.0", "Attribution", "Notes", "https://example.invalid/tafsir", "3333"),
            ("hadith-bukhari", "hadith", "Bukhari Test", "Imam Bukhari", "1.0", "Attribution", "Notes", "https://example.invalid/bukhari", "4444"),
        ]
        for sid, cat, title, author, ver, lic, notes, url, sha in sources:
            conn.execute(
                "INSERT INTO sources_manifest VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'reviewer', '2026-12-01T00:00:00Z', 'active')",
                (sid, cat, title, author, ver, lic, notes, url, sha),
            )

        conn.execute(
            "INSERT INTO surahs VALUES (2, 'تجربة', 'Al-Baqarah', 'Sapi Betina', 'madaniyah', 286)"
        )
        for ayah, text, tr in (
            (168, SYNTHETIC_ARABIC_1, "Terjemahan sintetis halal dan baik."),
            (172, SYNTHETIC_ARABIC_2, "Terjemahan sintetis syukur rezeki."),
        ):
            digest = compute_verse_sha256(2, ayah, text)
            conn.execute(
                "INSERT INTO quran_verses VALUES (2, ?, ?, ?, 'tanzil-test', ?)",
                (ayah, text, text, digest),
            )
            conn.execute(
                "INSERT INTO quran_translations VALUES (2, ?, 'id', 'kemenag-id', ?, NULL, 'kemenag-test')",
                (ayah, tr),
            )
            conn.execute(
                "INSERT INTO quran_translations_fts VALUES (2, ?, 'id', 'kemenag-id', ?)",
                (ayah, tr),
            )

        conn.execute(
            """
            INSERT INTO quran_word_morphology VALUES (
                2, 168, 1, 'تجربة', 'تجربة', 'رحم', 'N',
                '{"segments": [{"segment": 1, "form_arabic": "تجربة", "tag": "N", "features": ["STEM", "GEN"]}]}',
                'GEN', NULL, NULL, 'qac-test'
            )
            """
        )

        conn.execute(
            """
            INSERT INTO tafsir_entries VALUES (
                'taf-2-168-ok', 2, 168, 168, 'Tafsir Test', 'Ulama Klasik',
                'tafsir', 'Penjelasan terkurasi tentang halal dan baik.', 'id',
                'tafsir-test', 'approved', 'reviewer', '2026-12-01T00:00:00Z'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO tafsir_entries VALUES (
                'taf-2-168-draft', 2, 168, 168, 'Tafsir Draft', 'Anonim',
                'tafsir', 'Tidak boleh tampil.', 'id',
                'tafsir-test', 'draft', NULL, NULL
            )
            """
        )

        hadith_entries = [
            ("bukhari:1", "bukhari", "Wahyu", "1", SYNTHETIC_HADITH_SHAHIH, "Terjemahan hadits tentang niat amal.", "shahih", "Sahih al-Bukhari", "approved"),
            ("bukhari:9001", "bukhari", "Test", "9001", SYNTHETIC_HADITH_DHAIF, "Hadits dhaif tentang niat.", "dhaif", "Test", "approved"),
            ("bukhari:9002", "bukhari", "Test", "9002", SYNTHETIC_HADITH_DHAIF, "Hadits maudhu tentang niat.", "maudhu", "Test", "approved"),
            ("bukhari:9003", "bukhari", "Test", "9003", SYNTHETIC_HADITH_DRAFT, "Hadits shahih masih draft tentang niat.", "shahih", "Test", "draft"),
        ]
        for hid, col, book, num, matan, tr, grade, grader, rev in hadith_entries:
            conn.execute(
                "INSERT INTO hadiths VALUES (?, ?, ?, ?, ?, NULL, ?, ?, ?, NULL, 'hadith-bukhari', ?, 'reviewer', '2026-12-01T00:00:00Z')",
                (hid, col, book, num, matan, tr, grade, grader, rev),
            )
            conn.execute(
                "INSERT INTO hadiths_fts VALUES (?, ?, ?, ?)",
                (hid, col, num, tr),
            )

        conn.execute(
            "INSERT INTO scholarly_positions VALUES ('pos-1', 'niat', 'ijma_documented', 'Niat wajib pada ibadah.', 'Jumhur', 'Ref 1', 'approved', 'reviewer', '2026-12-01T00:00:00Z')"
        )
        conn.execute(
            "INSERT INTO scholarly_positions VALUES ('pos-2', 'niat', 'ikhtilaf', 'Rincian lafaz niat.', 'Sebagian Ulama', 'Ref 2', 'draft', NULL, NULL)"
        )
        conn.commit()
    finally:
        conn.close()

    manifest = {
        "schema_version": "m3-v1",
        "sqlite_filename": "islamic_core.sqlite",
        "sqlite_sha256": compute_file_sha256(db_path),
        "created_at": "2026-12-01T00:00:00Z",
        "verified_by": "reviewer",
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return db_path


class IslamicM2M3ApiTests(unittest.TestCase):
    def _client(self) -> TestClient:
        ASK_RATE_LIMITER.clear()
        ISLAMIC_RATE_LIMITER.clear()
        return TestClient(app)

    def test_hard_filters_reject_dhaif_maudhu_and_draft_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_full_test_corpus(Path(tmp))
            with IslamicCorpus.open(tmp) as corpus:
                self.assertIsNotNone(corpus.get_hadith("bukhari", "1"))
                self.assertIsNone(corpus.get_hadith("bukhari", "9001"))  # dhaif
                self.assertIsNone(corpus.get_hadith("bukhari", "9002"))  # maudhu
                self.assertIsNone(corpus.get_hadith("bukhari", "9003"))  # draft

                hits = corpus.search_hadiths("niat")
                self.assertEqual([h.hadith_id for h in hits], ["bukhari:1"])

                tafsir = corpus.get_tafsir(2, 168)
                self.assertEqual([t.entry_id for t in tafsir], ["taf-2-168-ok"])

                positions = corpus.get_scholarly_positions("niat")
                self.assertEqual([p.position_id for p in positions], ["pos-1"])

    def test_islamic_explorer_endpoints_work_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_full_test_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                with self._client() as client:
                    src_resp = client.get("/islamic/sources")
                    self.assertEqual(src_resp.status_code, 200)
                    self.assertEqual(len(src_resp.json()["sources"]), 5)

                    surah_resp = client.get("/islamic/surahs")
                    self.assertEqual(surah_resp.status_code, 200)
                    self.assertEqual(surah_resp.json()["surahs"][0]["surahNumber"], 2)

                    verse_resp = client.get("/islamic/quran/2/168")
                    self.assertEqual(verse_resp.status_code, 200)
                    v_data = verse_resp.json()
                    self.assertEqual(v_data["verse"]["textUthmani"], SYNTHETIC_ARABIC_1)
                    self.assertEqual(len(v_data["words"]), 1)
                    self.assertEqual(v_data["words"][0]["rootArabic"], "رحم")
                    self.assertEqual(len(v_data["tafsir"]), 1)

                    root_resp = client.get("/islamic/quran/root/رحم")
                    self.assertEqual(root_resp.status_code, 200)
                    self.assertEqual(root_resp.json()["count"], 1)

                    qsearch_resp = client.get("/islamic/quran/search", params={"q": "halal"})
                    self.assertEqual(qsearch_resp.status_code, 200)
                    self.assertEqual(qsearch_resp.json()["count"], 1)
                    self.assertEqual(qsearch_resp.json()["verses"][0]["ayahNumber"], 168)

                    hsearch_resp = client.get("/islamic/hadith/search", params={"q": "niat"})
                    self.assertEqual(hsearch_resp.status_code, 200)
                    self.assertEqual(hsearch_resp.json()["count"], 1)
                    self.assertEqual(hsearch_resp.json()["hadiths"][0]["hadithId"], "bukhari:1")

                    hdetail_resp = client.get("/islamic/hadith/bukhari/1")
                    self.assertEqual(hdetail_resp.status_code, 200)
                    self.assertEqual(hdetail_resp.json()["matanArabic"], SYNTHETIC_HADITH_SHAHIH)

                    # Rejected / missing / invalid cases
                    self.assertEqual(client.get("/islamic/hadith/bukhari/9001").status_code, 404)
                    self.assertEqual(client.get("/islamic/quran/2/255").status_code, 404)
                    self.assertEqual(client.get("/islamic/quran/0/1").status_code, 400)

    def test_islamic_endpoints_fail_closed_503_when_corpus_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                with self._client() as client:
                    resp = client.get("/islamic/quran/2/168")
                    self.assertEqual(resp.status_code, 503)

    def test_ask_supports_exact_hadith_and_topic_search_and_blocks_llm_hallucination(self) -> None:
        live_config = LocalLlmConfig(
            mode="live",
            strategy="priority",
            provider="ollama",
            model="qwen2.5:3b",
            ask_enabled=True,
            ollama=ProviderRuntimeConfig(enabled=True, base_url="http://127.0.0.1:11434"),
        )
        hallucinated = LlmResponse(
            provider="ollama",
            model="qwen2.5:3b",
            status="success",
            content="Selain itu HR. Muslim 9999 menyatakan نص كاذب",
        )
        with tempfile.TemporaryDirectory() as tmp:
            _build_full_test_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                with self._client() as client:
                    r_exact = client.post("/ask", json={"question": "Tunjukkan HR. Bukhari 1"})
                    self.assertEqual(r_exact.status_code, 200)
                    d_exact = r_exact.json()
                    self.assertEqual(d_exact["islamicEvidence"]["status"], "verified_match")
                    self.assertEqual(d_exact["islamicEvidence"]["hadiths"][0]["hadithId"], "bukhari:1")
                    self.assertIn(SYNTHETIC_HADITH_SHAHIH, d_exact["answer"])

                    r_topic = client.post("/ask", json={"question": "Apa hadits tentang niat?"})
                    self.assertEqual(r_topic.status_code, 200)
                    d_topic = r_topic.json()
                    self.assertEqual(d_topic["islamicEvidence"]["status"], "verified_match")
                    self.assertEqual(d_topic["islamicEvidence"]["hadiths"][0]["hadithId"], "bukhari:1")

                    r_qtopic = client.post("/ask", json={"question": "Tunjukkan ayat tentang halal"})
                    self.assertEqual(r_qtopic.status_code, 200)
                    d_qtopic = r_qtopic.json()
                    self.assertEqual(d_qtopic["islamicEvidence"]["status"], "verified_match")
                    self.assertEqual(d_qtopic["islamicEvidence"]["verses"][0]["ayahNumber"], 168)
                    self.assertEqual(len(d_qtopic["islamicEvidence"]["scholarlyNotes"]), 1)

                with (
                    patch("app.main.LocalLlmConfig.from_env", return_value=live_config),
                    patch(
                        "app.llm.http_providers.LiveOllamaProvider.generate",
                        new=AsyncMock(return_value=hallucinated),
                    ),
                ):
                    with self._client() as client:
                        r_guard = client.post("/ask", json={"question": "Tunjukkan HR. Bukhari 1"})
                        self.assertEqual(r_guard.status_code, 200)
                        ans = r_guard.json()["answer"]
                        self.assertIn(SYNTHETIC_HADITH_SHAHIH, ans)
                        self.assertNotIn("HR. Muslim 9999", ans)
                        self.assertNotIn("نص كاذب", ans)

    def test_post_llm_dalil_guard_blocks_hadith_numeric_prefix_and_smuggling_bypass(self) -> None:
        bundle = AllowedDalilBundle(hadith_refs=["hr. bukhari 1", "bukhari 1"])
        for bypass_text in (
            "HR. Bukhari 10 menjelaskan hal ini.",
            "HR. Bukhari 1999 menjelaskan hal ini.",
            "HR. Bukhari 1a menjelaskan hal ini.",
            "HR. Bukhari 9999 dan HR. Bukhari 1 menyebutkan hal ini.",
        ):
            with self.subTest(bypass_text=bypass_text):
                res = validate_llm_response(
                    LlmResponse(provider="ollama", model="qwen2.5:3b", status="success", content=bypass_text),
                    allowed_dalil_bundle=bundle,
                    enforce_dalil_verification=True,
                )
                self.assertEqual(res.status, "blocked")
                self.assertEqual(res.error_code, "unverified_dalil_in_llm_output")
                self.assertEqual(res.content, "")

        allowed = validate_llm_response(
            LlmResponse(
                provider="ollama",
                model="qwen2.5:3b",
                status="success",
                content="HR. Bukhari 1 menjelaskan tentang niat.",
            ),
            allowed_dalil_bundle=bundle,
            enforce_dalil_verification=True,
        )
        self.assertEqual(allowed.status, "success")

    def test_multi_collection_number_lookup_and_startup_corpus_requirement(self) -> None:
        from app.main import validate_islamic_corpus_on_startup

        with tempfile.TemporaryDirectory() as empty_dir:
            with patch.dict(
                os.environ,
                {
                    "VITANUSA_ISLAMIC_CORPUS_DIR": empty_dir,
                    "VITANUSA_REQUIRE_ISLAMIC_CORPUS": "true",
                },
            ):
                with self.assertRaises(RuntimeError):
                    validate_islamic_corpus_on_startup(app)

        with tempfile.TemporaryDirectory() as tmp:
            db_path = _build_full_test_corpus(Path(tmp))
            conn = sqlite3.connect(db_path)
            try:
                conn.execute(
                    """
                    INSERT INTO sources_manifest VALUES (
                        'hadith-abudawud', 'hadith', 'Sunan Abi Dawud', 'Tester',
                        '1', 'Public Domain', 'Test', 'https://example.org/abudawud',
                        'abcd', 'reviewer-test', '2026-12-01T00:00:00Z', 'active'
                    )
                    """
                )
                conn.execute(
                    """
                    INSERT INTO hadiths VALUES (
                        'abudawud:1', 'abudawud', 'Sunan', '1',
                        'تجربة حديث سنن ابي داود', NULL,
                        'Terjemahan hadits Sunan Abi Dawud nomor 1 yang shahih.',
                        'shahih', 'Al-Albani', 'Al-Albani: Sahih',
                        'hadith-abudawud', 'approved', 'reviewer-test', '2026-12-01T00:00:00Z'
                    )
                    """
                )
                # Under IS011 startup content gating, approved entries must not carry dhaif/maudhu grades.
                conn.execute(
                    "UPDATE hadiths SET review_status = 'rejected' WHERE hadith_id IN ('bukhari:9001', 'bukhari:9002')"
                )
                conn.commit()
            finally:
                conn.close()
            manifest_path = Path(tmp) / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["sqlite_sha256"] = compute_file_sha256(db_path)
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            with patch.dict(
                os.environ,
                {
                    "VITANUSA_ISLAMIC_CORPUS_DIR": tmp,
                    "VITANUSA_REQUIRE_ISLAMIC_CORPUS": "true",
                },
            ):
                self.assertEqual(validate_islamic_corpus_on_startup(app), "ready")
                with self._client() as client:
                    r_health = client.get("/health")
                    self.assertEqual(r_health.status_code, 200)
                    self.assertEqual(r_health.json()["islamicCorpus"], "ready")

                    r_num = client.get("/islamic/hadith/number/1")
                    self.assertEqual(r_num.status_code, 200)
                    d_num = r_num.json()
                    self.assertEqual(d_num["count"], 2)
                    self.assertEqual(
                        [h["collection"] for h in d_num["hadiths"]],
                        ["bukhari", "abudawud"],
                    )

                    r_ask = client.post("/ask", json={"question": "Tunjukkan HR. Abu Dawud 1"})
                    self.assertEqual(r_ask.status_code, 200)
                    d_ask = r_ask.json()
                    self.assertEqual(d_ask["islamicEvidence"]["status"], "verified_match")
                    self.assertEqual(d_ask["islamicEvidence"]["hadiths"][0]["collection"], "abudawud")

                    r_missing = client.get("/islamic/hadith/number/999999")
                    self.assertEqual(r_missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
