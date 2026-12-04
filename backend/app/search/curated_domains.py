"""Authoritative curated domain allowlist and spoofing-safe filtering for Web Search (T086)."""

from __future__ import annotations

from typing import Sequence
from urllib.parse import urlsplit

from .models import ProviderSearchResponse, SearchResult, SearchRouterResponse

CURATED_HEALTH_AND_ISLAMIC_DOMAINS: frozenset[str] = frozenset(
    {
        "who.int",
        "cdc.gov",
        "nih.gov",
        "ncbi.nlm.nih.gov",
        "pubmed.ncbi.nlm.nih.gov",
        "nhs.uk",
        "nice.org.uk",
        "kemkes.go.id",
        "ayosehat.kemkes.go.id",
        "bpom.go.id",
        "halal.go.id",
        "kemenag.go.id",
        "quran.kemenag.go.id",
        "mayoclinic.org",
    }
)


def extract_domain(url_or_domain: str) -> str:
    """Normalize a URL or bare hostname to its lowercase hostname without leading 'www.'."""
    raw = str(url_or_domain or "").strip()
    if not raw:
        return ""
    if "://" in raw:
        parsed = urlsplit(raw)
        if parsed.scheme.lower() not in {"http", "https"}:
            return ""
        host = parsed.hostname or ""
    else:
        parsed = urlsplit(f"https://{raw}")
        host = parsed.hostname or ""
    normalized = host.strip().lower().rstrip(".")
    if normalized.startswith("www."):
        normalized = normalized[4:]
    return normalized


def is_curated_domain(
    url_or_domain: str,
    allowed_domains: frozenset[str] = CURATED_HEALTH_AND_ISLAMIC_DOMAINS,
) -> bool:
    """Return True strictly for exact curated hosts or dot-delimited subdomains."""
    host = extract_domain(url_or_domain)
    if not host:
        return False
    for allowed in allowed_domains:
        if host == allowed or host.endswith(f".{allowed}"):
            return True
    return False


def filter_curated_results(
    results: Sequence[SearchResult],
    allowed_domains: frozenset[str] = CURATED_HEALTH_AND_ISLAMIC_DOMAINS,
) -> list[SearchResult]:
    """Filter SearchResult items to authoritative curated domains only."""
    filtered: list[SearchResult] = []
    for item in results:
        url_ok = is_curated_domain(item.url, allowed_domains) if item.url else True
        domain_ok = is_curated_domain(item.domain, allowed_domains) if item.domain else True
        if (item.url or item.domain) and url_ok and domain_ok:
            filtered.append(item)
    return filtered


def filter_router_response_curated(
    router_response: SearchRouterResponse,
    allowed_domains: frozenset[str] = CURATED_HEALTH_AND_ISLAMIC_DOMAINS,
) -> SearchRouterResponse:
    """Apply curated-domain filtering across aggregated results and per-provider responses."""
    filtered_providers: list[ProviderSearchResponse] = [
        provider_resp.model_copy(
            update={"results": filter_curated_results(provider_resp.results, allowed_domains)}
        )
        for provider_resp in router_response.provider_responses
    ]
    return router_response.model_copy(
        update={
            "results": filter_curated_results(router_response.results, allowed_domains),
            "provider_responses": filtered_providers,
        }
    )
