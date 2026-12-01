from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.islamic import compute_file_sha256, compute_verse_sha256
from app.llm.config import LocalLlmConfig, ProviderRuntimeConfig
from app.llm.models import LlmResponse
from app.main import ASK_RATE_LIMITER, app

# Synthetic Arabic placeholders (never real scripture fabricated in tests).
SYNTHETIC_ARABIC_168 = "تجربة نص عربي موثق للاية الاولى"
SYNTHETIC_ARABIC_172 = "تجربة نص عربي موثق للاية الثانية"

DDL_M1 = """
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
"""


def _build_temp_corpus(root: Path) -> Path:
    db_path = root / "islamic_core.sqlite"
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(DDL_M1)
        conn.execute(
            """
            INSERT INTO sources_manifest VALUES (
                'tanzil-test', 'quran_text', 'Synthetic Tanzil Fixture',
                'Test Fixture', 'v1', 'Verbatim', 'Test only',
                'https://example.invalid/tanzil', '0000', 'reviewer-test',
                '2026-12-01T00:00:00Z', 'active'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO sources_manifest VALUES (
                'kemenag-test', 'quran_translation', 'Synthetic Kemenag Fixture',
                'Test Fixture', 'v1', 'Attribution', 'Test only',
                'https://example.invalid/kemenag', '1111', 'reviewer-test',
                '2026-12-01T00:00:00Z', 'active'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO surahs VALUES (
                2, 'تجربة اسم السورة', 'Al-Baqarah', 'Sapi Betina', 'madaniyah', 286
            )
            """
        )
        for ayah, text, tr_text in (
            (168, SYNTHETIC_ARABIC_168, "Terjemahan sintetis 168."),
            (172, SYNTHETIC_ARABIC_172, "Terjemahan sintetis 172."),
        ):
            digest = compute_verse_sha256(2, ayah, text)
            conn.execute(
                "INSERT INTO quran_verses VALUES (2, ?, ?, ?, 'tanzil-test', ?)",
                (ayah, text, text, digest),
            )
            conn.execute(
                "INSERT INTO quran_translations VALUES (2, ?, 'id', 'kemenag-id', ?, NULL, 'kemenag-test')",
                (ayah, tr_text),
            )
        conn.commit()
    finally:
        conn.close()

    manifest = {
        "schema_version": "m1-v1",
        "sqlite_filename": "islamic_core.sqlite",
        "sqlite_sha256": compute_file_sha256(db_path),
        "created_at": "2026-12-01T00:00:00Z",
        "verified_by": "reviewer-test",
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return db_path


class IslamicAskIntegrationTests(unittest.TestCase):
    def _post_ask(self, question: str) -> dict:
        ASK_RATE_LIMITER.clear()
        with TestClient(app) as client:
            response = client.post("/ask", json={"question": question})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_exact_verse_lookup_returns_verified_separated_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask("Tunjukkan QS 2:168")

        evidence = payload["islamicEvidence"]
        self.assertIsNotNone(evidence)
        self.assertEqual(evidence["status"], "verified_match")
        self.assertEqual(len(evidence["verses"]), 1)
        verse = evidence["verses"][0]
        self.assertEqual(verse["surahNumber"], 2)
        self.assertEqual(verse["ayahNumber"], 168)
        self.assertEqual(verse["textUthmani"], SYNTHETIC_ARABIC_168)
        self.assertEqual(verse["translationId"], "Terjemahan sintetis 168.")
        self.assertEqual(verse["sourceRef"], "tanzil-test + kemenag-test")
        self.assertIn(SYNTHETIC_ARABIC_168, payload["answer"])
        self.assertIn("Terjemahan sintetis 168.", payload["answer"])

    def test_multi_verse_lookup_keeps_verses_distinct_never_merged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask("Bandingkan QS 2:168 dan QS 2:172")

        evidence = payload["islamicEvidence"]
        self.assertEqual(evidence["status"], "verified_match")
        self.assertEqual(len(evidence["verses"]), 2)
        self.assertEqual(evidence["verses"][0]["ayahNumber"], 168)
        self.assertEqual(evidence["verses"][0]["textUthmani"], SYNTHETIC_ARABIC_168)
        self.assertEqual(evidence["verses"][1]["ayahNumber"], 172)
        self.assertEqual(evidence["verses"][1]["textUthmani"], SYNTHETIC_ARABIC_172)

    def test_missing_verse_returns_not_in_verified_corpus_without_fabrication(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask("Tunjukkan QS 2:255")

        evidence = payload["islamicEvidence"]
        self.assertEqual(evidence["status"], "not_in_verified_corpus")
        self.assertEqual(evidence["verses"], [])
        self.assertIn("belum tersedia", payload["answer"].lower())

    def test_missing_or_corrupted_corpus_fails_closed_as_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask("Tunjukkan QS 2:168")

        evidence = payload["islamicEvidence"]
        self.assertEqual(evidence["status"], "corpus_unavailable")
        self.assertEqual(evidence["verses"], [])
        self.assertIn("menolak mengarang dalil", payload["answer"].lower())

    def test_emergency_overrides_verse_request_and_keeps_emergency_response(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask("Saya sesak napas berat, tunjukkan QS 2:168")

        self.assertEqual(payload["safetyLevel"], "emergency")
        self.assertIsNone(payload["islamicEvidence"])
        self.assertIn("tanda bahaya", payload["answer"].lower())
        self.assertNotIn(SYNTHETIC_ARABIC_168, payload["answer"])

    def test_islamic_boundary_blocks_final_fatwa_even_with_verse_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask(
                    "Apakah produk ini pasti halal menurut Islam? Tunjukkan QS 2:168"
                )

        self.assertTrue(payload["policyDecision"]["responseBlocked"])
        self.assertEqual(payload["islamicEvidence"]["status"], "boundary_restricted")
        self.assertEqual(payload["islamicEvidence"]["verses"], [])

    def test_non_islamic_query_preserves_legacy_ask_response_contract(self) -> None:
        payload = self._post_ask("Apa itu VitaCheck?")
        self.assertIsNone(payload["islamicEvidence"])
        for legacy_field in (
            "question",
            "intent",
            "safetyLevel",
            "answer",
            "disclaimer",
            "recommendedAction",
            "actions",
            "sources",
            "quranicReflection",
            "policyDecision",
            "sessionId",
        ):
            self.assertIn(legacy_field, payload)

    def test_live_llm_hallucination_falls_back_to_verified_deterministic_answer(self) -> None:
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
            content="Tambahan: QS 2:255 berbunyi نص اخر غير موثق",
        )
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with (
                patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}),
                patch("app.main.LocalLlmConfig.from_env", return_value=live_config),
                patch(
                    "app.llm.http_providers.LiveOllamaProvider.generate",
                    new=AsyncMock(return_value=hallucinated),
                ),
            ):
                payload = self._post_ask("Tunjukkan QS 2:168")

        self.assertIn(SYNTHETIC_ARABIC_168, payload["answer"])
        self.assertNotIn("QS 2:255", payload["answer"])
        self.assertNotIn("نص اخر غير موثق", payload["answer"])

    def test_non_blocking_medical_caution_preserved_with_verified_verse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask("Saya sedang hamil, tunjukkan QS 2:168")

        self.assertEqual(payload["islamicEvidence"]["status"], "verified_match")
        self.assertIn(SYNTHETIC_ARABIC_168, payload["answer"])
        self.assertIn("Catatan kebijakan:", payload["answer"])

    def test_explicit_hadith_query_without_verse_numbers_surfaces_honest_uncertainty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_temp_corpus(Path(tmp))
            with patch.dict(os.environ, {"VITANUSA_ISLAMIC_CORPUS_DIR": tmp}):
                payload = self._post_ask("Apa hadits tentang menjaga kesehatan?")

        self.assertEqual(payload["islamicEvidence"]["status"], "not_in_verified_corpus")
        self.assertIn("belum tersedia pada korpus terverifikasi", payload["answer"].lower())
        self.assertNotIn("senang mengobrol", payload["answer"].lower())


if __name__ == "__main__":
    unittest.main()
