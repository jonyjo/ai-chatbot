"""
Embedding model service with caching.
"""

from __future__ import annotations

from typing import List, Optional
from app.services.model_cache import ModelCache
from app.utils.logging import get_logger

logger = get_logger("services.embeddings")


class EmbeddingService:
    """Manages the sentence-transformer embedding model with caching."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self._model_name = model_name
        self._model = None  # Will be loaded from cache

    # ── Public API ───────────────────────────────────────────────────────

    def encode(self, text: str) -> List[float]:
        """Encode a single string into an embedding vector."""
        model = self._get_model()
        embedding = model.encode(text)
        return embedding.tolist()

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """Encode multiple strings into embedding vectors."""
        model = self._get_model()
        embeddings = model.encode(texts)
        return embeddings.tolist()

    # ── Internals ────────────────────────────────────────────────────────

    def _get_model(self):
        """Lazy-load the model from cache."""
        if self._model is None:
            logger.info("Loading embedding model from cache: %s", self._model_name)
            self._model = ModelCache.get_embedding_model(self._model_name)
            logger.info("Embedding model loaded from cache successfully")
        return self._model

    @property
    def model_name(self) -> str:
        return self._model_name