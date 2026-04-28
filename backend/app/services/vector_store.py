"""
Vector Store Service - manages ChromaDB collections for document storage and retrieval.
"""

import uuid
from typing import Any, Dict, List, Optional, Tuple

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings
from app.core.logging import setup_logging
from app.services.embedding_service import EmbeddingService

logger = setup_logging(__name__)


class VectorStoreService:
    """ChromaDB-backed vector store with async-friendly interface."""

    def __init__(self):
        self._client: chromadb.AsyncHttpClient | None = None
        self._collection = None
        self._embedding_svc = EmbeddingService()

    async def initialize(self):
        """Connect to ChromaDB and ensure collection exists."""
        await self._embedding_svc.initialize()

        try:
            self._client = await chromadb.AsyncHttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
            )
            logger.info(
                "Connected to ChromaDB",
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
            )
        except Exception:
            # Fall back to in-process persistent client (useful for local dev)
            logger.warning("ChromaDB HTTP unavailable — using local persistent client")
            self._client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIR,
                settings=ChromaSettings(anonymized_telemetry=False),
            )

        self._collection = self._client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Vector store ready", collection=settings.CHROMA_COLLECTION)

    async def close(self):
        pass  # ChromaDB client cleanup handled by GC

    # ─── Ingest ───────────────────────────────────────────────────────────────

    async def add_chunks(
        self,
        chunks: List[str],
        document_id: str,
        document_title: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Embed and store text chunks; return number of chunks added."""
        if not chunks:
            return 0

        embeddings = await self._embedding_svc.embed_batch(chunks)
        ids = [f"{document_id}_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "document_id": document_id,
                "document_title": document_title,
                "chunk_index": i,
                **(metadata or {}),
            }
            for i in range(len(chunks))
        ]

        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )
        logger.info("Chunks added", document_id=document_id, count=len(chunks))
        return len(chunks)

    # ─── Retrieval ────────────────────────────────────────────────────────────

    async def query(
        self,
        query_text: str,
        top_k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """
        Semantic search over stored chunks.

        Returns list of (chunk_text, similarity_score, metadata) tuples.
        """
        query_embedding = await self._embedding_svc.embed_text(query_text)

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self._collection.count() or 1),
            where=where,
            include=["documents", "distances", "metadatas"],
        )

        output: List[Tuple[str, float, Dict[str, Any]]] = []
        docs = results.get("documents", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        for doc, dist, meta in zip(docs, distances, metas):
            # ChromaDB cosine distance → similarity score
            score = 1.0 - dist
            output.append((doc, score, meta))

        return output

    # ─── Management ───────────────────────────────────────────────────────────

    async def delete_document(self, document_id: str) -> int:
        """Remove all chunks belonging to a document."""
        results = self._collection.get(where={"document_id": document_id})
        ids = results.get("ids", [])
        if ids:
            self._collection.delete(ids=ids)
        logger.info("Document deleted", document_id=document_id, chunks_removed=len(ids))
        return len(ids)

    async def document_exists(self, document_id: str) -> bool:
        results = self._collection.get(
            where={"document_id": document_id}, limit=1
        )
        return bool(results.get("ids"))

    def collection_count(self) -> int:
        return self._collection.count() if self._collection else 0
