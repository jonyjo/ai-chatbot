"""
RAG (Retrieval-Augmented Generation) service.

Handles vector-similarity search against ChromaDB to provide
relevant context for the LLM prompt.
"""

from __future__ import annotations

from typing import List, Optional

import chromadb

from app.services.embeddings import EmbeddingService
from app.utils.logging import get_logger

logger = get_logger("services.rag")


class RAGService:
    """Retrieves relevant document chunks from the vector store."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        chroma_path: str = "./chroma_db",
        collection_name: str = "docs",
        top_k: int = 3,
    ) -> None:
        self._embedding_service = embedding_service
        self._top_k = top_k
        self._collection_name = collection_name

        logger.info(
            "Connecting to ChromaDB at '%s', collection='%s'",
            chroma_path,
            collection_name,
        )
        self._client = chromadb.PersistentClient(path=chroma_path)
        self._collection = self._get_or_create_collection()

    # ── Public API ───────────────────────────────────────────────────────

    def retrieve(self, query: str, top_k: Optional[int] = None) -> str:
        """
        Retrieve the most relevant document chunks for a query.

        Args:
            query: The user's question.
            top_k: Override the default number of results.

        Returns:
            Concatenated context string, or empty string if nothing found.
        """
        k = top_k or self._top_k

        try:
            count = self._collection.count()
            if count == 0:
                logger.warning("Collection '%s' is empty — no context available", self._collection_name)
                return ""

            embedding = self._embedding_service.encode(query)

            results = self._collection.query(
                query_embeddings=[embedding],
                n_results=min(k, count),
            )

            documents = results.get("documents", [[]])[0]
            context = "\n\n".join(documents)

            logger.debug(
                "Retrieved %d chunks for query: '%s...'",
                len(documents),
                query[:60],
            )
            return context

        except Exception as e:
            logger.error("RAG retrieval failed: %s", e)
            return ""

    def add_documents(self, documents: List[str], embeddings: List[List[float]], ids: List[str]) -> None:
        """Add document chunks with their embeddings to ChromaDB."""
        try:
            self._collection.add(
                documents=documents,
                embeddings=embeddings,
                ids=ids,
            )
            logger.info("Successfully added %d documents to collection '%s'", len(documents), self._collection_name)
        except Exception as e:
            logger.error("Failed to add documents to ChromaDB: %s", e)
            raise

    @property
    def collection_count(self) -> int:
        """Return the number of documents in the collection."""
        try:
            return self._collection.count()
        except Exception:
            return 0

    # ── Internals ────────────────────────────────────────────────────────

    def _get_or_create_collection(self):
        """Get or create the ChromaDB collection."""
        try:
            return self._client.get_or_create_collection(self._collection_name)
        except Exception as e:
            logger.error("Failed to access collection '%s': %s", self._collection_name, e)
            raise
