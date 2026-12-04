"""Lightweight runtime metrics and health dashboard builder (T073)."""

from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock
import time
from typing import Any

from .knowledge.embeddings import LocalEmbeddingConfig
from .knowledge.retrieval import get_default_vitanusa_index
from .llm.config import LocalLlmConfig
from .search.config import WebSearchConfig


@dataclass(slots=True)
class RuntimeMetrics:
    """Thread-safe in-memory counters and latency accumulator for HTTP requests."""

    started_at_monotonic: float = field(default_factory=time.monotonic)
    total_requests: int = 0
    ask_requests: int = 0
    emergency_triggers: int = 0
    error_responses: int = 0
    total_latency_ms: float = 0.0
    _lock: Lock = field(default_factory=Lock, repr=False, compare=False)

    def record_request(self, path: str, status_code: int, latency_ms: float) -> None:
        """Record one completed HTTP request in a thread-safe manner."""
        with self._lock:
            self.total_requests += 1
            if path in {"/ask", "/ask/stream"}:
                self.ask_requests += 1
            if status_code >= 400:
                self.error_responses += 1
            if latency_ms >= 0.0:
                self.total_latency_ms += float(latency_ms)

    def record_emergency_trigger(self) -> None:
        """Increment counter when /ask safety pipeline detects a medical emergency."""
        with self._lock:
            self.emergency_triggers += 1

    def snapshot(self) -> dict[str, Any]:
        """Return JSON-serializable runtime metrics snapshot."""
        with self._lock:
            uptime_seconds = max(0.0, time.monotonic() - self.started_at_monotonic)
            avg_latency = (
                (self.total_latency_ms / self.total_requests)
                if self.total_requests > 0
                else 0.0
            )
            return {
                "uptimeSeconds": round(uptime_seconds, 2),
                "totalRequests": self.total_requests,
                "askRequests": self.ask_requests,
                "emergencyTriggers": self.emergency_triggers,
                "errorResponses": self.error_responses,
                "avgLatencyMs": round(avg_latency, 3),
            }


RUNTIME_METRICS = RuntimeMetrics()


def build_health_dashboard(
    app_state: Any,
    metrics: RuntimeMetrics = RUNTIME_METRICS,
) -> dict[str, Any]:
    """Assemble detailed read-only observability snapshot across backend subsystems."""
    try:
        knowledge_chunks = len(get_default_vitanusa_index().chunks)
    except Exception:
        knowledge_chunks = 0

    corpus_status = getattr(app_state, "islamic_corpus_status", "unknown")
    corpus_audit = getattr(app_state, "islamic_corpus_audit", None)
    llm_cfg = LocalLlmConfig.from_env()
    emb_cfg = LocalEmbeddingConfig.from_env()
    search_cfg = WebSearchConfig.from_env()

    return {
        "status": "healthy",
        "service": "vitanusa-ai-backend",
        "islamicCorpus": corpus_status,
        "islamicCorpusAudit": corpus_audit,
        "knowledgeIndexChunks": knowledge_chunks,
        "capabilities": {
            "knowledgeEngine": knowledge_chunks > 0,
            "islamicLayer": corpus_status == "ready",
            "arabicVerification": True,
            "answerVerification": True,
            "sseStreaming": True,
            "curatedWebSearch": True,
            "localEmbeddingsConfigured": emb_cfg.enabled,
        },
        "runtime": {
            "localLlmMode": llm_cfg.mode,
            "localLlmModel": llm_cfg.model,
            "embeddingModel": emb_cfg.model,
            "webSearchMode": search_cfg.mode,
        },
        "metrics": metrics.snapshot(),
    }


__all__ = [
    "RUNTIME_METRICS",
    "RuntimeMetrics",
    "build_health_dashboard",
]
