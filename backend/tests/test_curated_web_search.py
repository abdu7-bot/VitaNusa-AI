"""Unit and API tests for curated domain web search filtering (T086)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app
from app.search.curated_domains import extract_domain, filter_curated_results, is_curated_domain
from app.search.models import ProviderSearchResponse, SearchResult, SearchRouterResponse


class CuratedWebSearchTests(unittest.TestCase):
    """Verify domain extraction, anti-spoofing allowlist, and /search/preview curatedOnly."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_is_curated_domain_accepts_subdomains_and_blocks_spoofing(self) -> None:
        self.assertEqual(extract_domain("https://www.WHO.INT/news-room/fact-sheets"), "who.int")
        self.assertTrue(is_curated_domain("https://iris.who.int/handle/123"))
        self.assertTrue(is_curated_domain("https://ayosehat.kemkes.go.id/topik-penyakit"))
        self.assertTrue(is_curated_domain("https://quran.kemenag.go.id"))

        # Spoofing / lookalike / non-http schemes must be rejected.
        self.assertFalse(is_curated_domain("https://who.int.evil.com/fake"))
        self.assertFalse(is_curated_domain("https://fakekemkes.go.id"))
        self.assertFalse(is_curated_domain("javascript:alert(1)"))

    def test_filter_curated_results_removes_untrusted_domains(self) -> None:
        trusted = SearchResult(
            title="WHO Sleep Guidance",
            url="https://www.who.int/health-topics/sleep",
            snippet="Official overview",
            domain="who.int",
            provider="duckduckgo",
            score=0.9,
        )
        untrusted = SearchResult(
            title="Miracle Cure Blog",
            url="https://blog-herbal-ajaib.example/promo",
            snippet="Promo",
            domain="blog-herbal-ajaib.example",
            provider="duckduckgo",
            score=0.8,
        )
        filtered = filter_curated_results([untrusted, trusted])
        self.assertEqual([item.domain for item in filtered], ["who.int"])

    def test_search_preview_endpoint_respects_curated_only_flag(self) -> None:
        trusted = SearchResult(
            title="Kemkes Ayo Sehat",
            url="https://ayosehat.kemkes.go.id/hidrasi",
            snippet="Rujukan edukasi hidrasi",
            domain="ayosehat.kemkes.go.id",
            provider="mock",
            is_mock=True,
        )
        untrusted = SearchResult(
            title="Unknown Forum",
            url="https://forum-bebas.example/tidur",
            snippet="Opini anonim",
            domain="forum-bebas.example",
            provider="mock",
            is_mock=True,
        )
        mock_router_response = SearchRouterResponse(
            mode="mock",
            strategy="priority",
            query="manfaat minum air putih",
            providers_requested=["mock"],
            providers_completed=["mock"],
            provider_responses=[
                ProviderSearchResponse(
                    provider="mock",
                    status="mock",
                    results=[untrusted, trusted],
                    is_mock=True,
                )
            ],
            results=[untrusted, trusted],
            is_mock=True,
        )

        env = {"WEB_SEARCH_MODE": "mock", "WEB_SEARCH_PREVIEW_ENABLED": "true"}
        with patch.dict(os.environ, env, clear=False), patch(
            "app.main.SearchRouter.route",
            new=AsyncMock(return_value=mock_router_response),
        ):
            unfiltered = self.client.post(
                "/search/preview",
                json={"query": "manfaat minum air putih", "curatedOnly": False},
            )
            curated = self.client.post(
                "/search/preview",
                json={"query": "manfaat minum air putih", "curatedOnly": True},
            )

        self.assertEqual(unfiltered.status_code, 200)
        self.assertEqual(len(unfiltered.json()["results"]), 2)

        self.assertEqual(curated.status_code, 200)
        curated_payload = curated.json()
        self.assertEqual(len(curated_payload["results"]), 1)
        self.assertEqual(curated_payload["results"][0]["domain"], "ayosehat.kemkes.go.id")
        self.assertEqual(len(curated_payload["provider_responses"][0]["results"]), 1)


if __name__ == "__main__":
    unittest.main()
