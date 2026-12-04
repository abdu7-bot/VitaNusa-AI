"""Dense local semantic embeddings via Ollama with persistent SQLite vector cache (T084)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sqlite3
import threading
from typing import Sequence
import urllib.error
import urllib.request

from .provenance import KnowledgeChunk


def _bool_env(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = float(raw.strip())
    except ValueError:
        return default
    return value if value > 0.0 else default


def _default_cache_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "embeddings_cache.sqlite"


@dataclass(frozen=True, slots=True)
class LocalEmbeddingConfig:
    """Configuration for optional 100% local Ollama semantic embeddings."""

    enabled: bool = False
    model: str = "nomic-embed-text"
    base_url: str = "http://127.0.0.1:11434"
    timeout_seconds: float = 4.0
    cache_path: Path | None = None

    @classmethod
    def from_env(cls) -> "LocalEmbeddingConfig":
        model = os.getenv("LOCAL_EMBEDDING_MODEL", "").strip() or os.getenv("OLLAMA_EMBEDDING_MODEL", "").strip() or "nomic-embed-text"
        base_url = (os.getenv("OLLAMA_BASE_URL", "").strip() or "http://127.0.0.1:11434").rstrip("/")
        raw_cache = os.getenv("LOCAL_EMBEDDING_CACHE_PATH", "").strip()
        cache_path = Path(raw_cache) if raw_cache else _default_cache_path()
        return cls(
            enabled=_bool_env("LOCAL_EMBEDDING_ENABLED", False),
            model=model,
            base_url=base_url,
            timeout_seconds=_float_env("LOCAL_EMBEDDING_TIMEOUT_SECONDS", 4.0),
            cache_path=cache_path,
        )


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute normalized cosine similarity clamped to [0.0, 1.0]."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for a, b in zip(vec_a, vec_b):
        fa = float(a)
        fb = float(b)
        dot += fa * fb
        norm_a += fa * fa
        norm_b += fb * fb
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    raw = dot / (math.sqrt(norm_a) * math.sqrt(norm_b))
    if raw <= 0.0:
        return 0.0
    if raw >= 1.0:
        return 1.0
    return raw


class SQLiteEmbeddingCache:
    """Thread-safe SQLite vector cache keyed by (model, content_sha256)."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else _default_cache_path()
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chunk_embeddings (
                cache_key TEXT PRIMARY KEY,
                model TEXT NOT NULL,
                content_sha256 TEXT NOT NULL,
                dimensions INTEGER NOT NULL,
                vector_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    @staticmethod
    def _make_key(model: str, content_sha256: str) -> str:
        return f"{model.strip()}::{content_sha256.strip()}"

    def get(self, model: str, content_sha256: str) -> tuple[float, ...] | None:
        cache_key = self._make_key(model, content_sha256)
        with self._lock:
            row = self._conn.execute(
                "SELECT vector_json FROM chunk_embeddings WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        if row is None:
            return None
        try:
            parsed = json.loads(row[0])
        except (TypeError, json.JSONDecodeError):
            return None
        if not isinstance(parsed, list) or not parsed:
            return None
        try:
            return tuple(float(item) for item in parsed)
        except (TypeError, ValueError):
            return None

    def put(self, model: str, content_sha256: str, vector: Sequence[float]) -> None:
        cleaned = [float(item) for item in vector]
        if not cleaned:
            return
        cache_key = self._make_key(model, content_sha256)
        now_iso = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(cleaned, separators=(",", ":"))
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO chunk_embeddings (cache_key, model, content_sha256, dimensions, vector_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    dimensions = excluded.dimensions,
                    vector_json = excluded.vector_json,
                    updated_at = excluded.updated_at
                """,
                (cache_key, model.strip(), content_sha256.strip(), len(cleaned), payload, now_iso),
            )
            self._conn.commit()

    def stats(self) -> dict[str, int]:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM chunk_embeddings").fetchone()
        count = int(row[0]) if row else 0
        return {"entries": count}

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def __enter__(self) -> "SQLiteEmbeddingCache":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()


class OllamaEmbeddingClient:
    """Fail-safe synchronous local Ollama /api/embeddings client."""

    def __init__(self, config: LocalEmbeddingConfig | None = None) -> None:
        self.config = config or LocalEmbeddingConfig.from_env()

    def embed_text(self, text: str) -> tuple[float, ...] | None:
        """Compute embedding vector via local Ollama, returning None on disable/error."""
        cleaned = text.strip()
        if not self.config.enabled or not cleaned or not self.config.model:
            return None
        url = f"{self.config.base_url.rstrip('/')}/api/embeddings"
        body = json.dumps({"model": self.config.model, "prompt": cleaned}).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                raw_payload = response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return None
        try:
            data = json.loads(raw_payload)
        except json.JSONDecodeError:
            return None
        raw_vector = data.get("embedding")
        if not isinstance(raw_vector, list) or not raw_vector:
            return None
        try:
            return tuple(float(value) for value in raw_vector)
        except (TypeError, ValueError):
            return None

    def embed_chunk_with_cache(
        self,
        chunk: KnowledgeChunk,
        *,
        cache: SQLiteEmbeddingCache | None = None,
    ) -> tuple[float, ...] | None:
        """Fetch chunk embedding from cache first, persisting on fresh compute."""
        content_hash = chunk.provenance.chunk_sha256
        if cache is not None:
            cached = cache.get(self.config.model, content_hash)
            if cached is not None:
                return cached
        if not self.config.enabled:
            return None
        composite_text = f"{chunk.provenance.source_title}\n{chunk.text}".strip()
        computed = self.embed_text(composite_text)
        if computed is not None and cache is not None:
            cache.put(self.config.model, content_hash, computed)
        return computed
