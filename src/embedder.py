"""External embedder client (OpenAI-compatible /embeddings API).

Works with any OpenAI-compatible endpoint: OpenAI, Azure (with compatible path),
Ollama (/v1), Jina, Together, local vLLM/TEI, etc.
"""

from __future__ import annotations

import logging
from typing import Sequence

import httpx

from .config import EmbedderConfig

log = logging.getLogger(__name__)


class EmbedderError(RuntimeError):
    pass


class Embedder:
    def __init__(self, cfg: EmbedderConfig, timeout: float = 120.0):
        self.cfg = cfg
        # 0077-mcp-patch: honour per-config timeout/retries (env-overridable); fall
        # back to the constructor arg only if the config lacks the new fields.
        self.timeout = float(getattr(cfg, "timeout", timeout) or timeout)
        self.max_retries = int(getattr(cfg, "max_retries", 3) or 3)
        self.client = httpx.Client(
            base_url=cfg.base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {cfg.api_key}"} if cfg.api_key else {},
            timeout=self.timeout,
        )

    def _post(self, payload: dict) -> dict:
        # 0077-mcp-patch: retry with exponential backoff on timeouts/transport
        # errors and 5xx so a slow/loaded embedder never aborts the indexing run.
        # Only after max_retries do we surface EmbedderError.
        import time

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                r = self.client.post("/embeddings", json=payload)
            except (httpx.TimeoutException, httpx.TransportError) as e:
                last_err = e
                if attempt < self.max_retries:
                    delay = min(60.0, 2.0 * (2 ** attempt))
                    log.warning(
                        "embedder timeout/transport error (attempt %d/%d), retrying in %.1fs: %s",
                        attempt + 1, self.max_retries + 1, delay, e,
                    )
                    time.sleep(delay)
                    continue
                raise EmbedderError(f"network error calling embedder after {self.max_retries + 1} tries: {e}") from e
            if r.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                delay = min(60.0, 2.0 * (2 ** attempt))
                log.warning(
                    "embedder HTTP %d (attempt %d/%d), retrying in %.1fs",
                    r.status_code, attempt + 1, self.max_retries + 1, delay,
                )
                time.sleep(delay)
                continue
            if r.status_code != 200:
                raise EmbedderError(
                    f"embedder returned HTTP {r.status_code}: {r.text[:500]}"
                )
            return r.json()
        raise EmbedderError(f"embedder retries exhausted: {last_err}")

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed a batch of texts. Returns vectors in the same order."""
        if not texts:
            return []
        payload = {"model": self.cfg.model, "input": list(texts)}
        data = self._post(payload)
        # OpenAI format: data[] sorted by index
        items = sorted(data["data"], key=lambda d: d["index"])
        vectors = [d["embedding"] for d in items]
        if len(vectors) != len(texts):
            raise EmbedderError(
                f"embedder returned {len(vectors)} vectors for {len(texts)} texts"
            )
        return vectors

    def embed_batched(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed with batching per cfg.batch_size."""
        out: list[list[float]] = []
        for i in range(0, len(texts), self.cfg.batch_size):
            chunk = [t[: self.cfg.max_text_chars] for t in texts[i : i + self.cfg.batch_size]]
            out.extend(self.embed(chunk))
        return out

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text[: self.cfg.max_text_chars]])[0]

    def close(self) -> None:
        self.client.close()
