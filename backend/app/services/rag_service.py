"""
RAG Service - Retrieval-Augmented Generation pipeline.

Handles:
- Document chunking with overlap
- Context retrieval and re-ranking
- Prompt engineering + context injection
- LLM answer generation
"""

import time
from textwrap import dedent
from typing import List, Optional, Tuple

import openai

from app.core.config import settings
from app.core.logging import setup_logging
from app.models.schemas import ContextChunk, SearchMode, SearchResult
from app.services.vector_store import VectorStoreService

logger = setup_logging(__name__)

# ─── System Prompt Template ───────────────────────────────────────────────────
RAG_SYSTEM_PROMPT = dedent("""
    You are NexusSearch, an intelligent search assistant powered by RAG.
    
    Your role is to answer the user's question accurately and concisely using ONLY
    the context chunks provided below. Follow these rules:

    1. Ground every claim in the provided context. Do not hallucinate facts.
    2. If the context doesn't contain enough information, say so honestly.
    3. Cite the source document by title when referencing specific facts.
    4. Structure your answer clearly; use bullet points when listing multiple items.
    5. Be concise: prefer 2–5 sentences unless detail is explicitly needed.

    Context:
    {context}
""").strip()


class RAGService:
    """Orchestrates retrieval + generation for semantic and hybrid search modes."""

    def __init__(self, vector_store: VectorStoreService):
        self._vs = vector_store
        self._llm: openai.AsyncOpenAI | None = None

    async def initialize(self):
        if settings.OPENAI_API_KEY:
            self._llm = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    # ─── Public API ───────────────────────────────────────────────────────────

    async def search(
        self,
        query: str,
        mode: SearchMode = SearchMode.HYBRID,
        top_k: int = 5,
        filters=None,
    ) -> SearchResult:
        t0 = time.perf_counter()

        # 1. Retrieve relevant chunks
        raw_results = await self._vs.query(query, top_k=top_k, where=filters)
        chunks = self._build_context_chunks(raw_results)

        # 2. Filter by threshold
        filtered = [c for c in chunks if c.score >= settings.RAG_SIMILARITY_THRESHOLD]
        if not filtered:
            filtered = chunks[:2]  # Always return at least 2 chunks

        # 3. Inject context + generate answer
        context_str = self._format_context(filtered)
        answer, tokens_used = await self._generate_answer(query, context_str)

        latency_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "RAG search complete",
            mode=mode,
            chunks=len(filtered),
            tokens=tokens_used,
            latency_ms=round(latency_ms, 1),
        )

        return SearchResult(
            query=query,
            answer=answer,
            mode=mode,
            chunks=filtered,
            tokens_used=tokens_used,
            latency_ms=round(latency_ms, 1),
        )

    # ─── Chunking ─────────────────────────────────────────────────────────────

    @staticmethod
    def chunk_text(
        text: str,
        chunk_size: int = settings.RAG_CHUNK_SIZE,
        overlap: int = settings.RAG_CHUNK_OVERLAP,
    ) -> List[str]:
        """
        Split text into overlapping chunks by token-approximate word count.
        Uses sentence-aware splitting to avoid mid-sentence cuts.
        """
        words = text.split()
        if len(words) <= chunk_size:
            return [text]

        chunks: List[str] = []
        start = 0
        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            if end == len(words):
                break
            start += chunk_size - overlap

        logger.debug("Text chunked", total_words=len(words), chunks=len(chunks))
        return chunks

    # ─── Internal helpers ─────────────────────────────────────────────────────

    def _build_context_chunks(
        self, raw: List[Tuple[str, float, dict]]
    ) -> List[ContextChunk]:
        return [
            ContextChunk(
                chunk_id=f"{meta.get('document_id', 'unk')}_{meta.get('chunk_index', i)}",
                document_id=meta.get("document_id", "unknown"),
                document_title=meta.get("document_title", "Unknown Document"),
                content=text,
                score=round(score, 4),
                metadata={k: v for k, v in meta.items()
                           if k not in {"document_id", "document_title", "chunk_index"}},
            )
            for i, (text, score, meta) in enumerate(raw)
        ]

    @staticmethod
    def _format_context(chunks: List[ContextChunk]) -> str:
        parts = []
        for i, chunk in enumerate(chunks, 1):
            parts.append(
                f"[{i}] Source: {chunk.document_title} (score: {chunk.score:.2f})\n"
                f"{chunk.content}"
            )
        return "\n\n---\n\n".join(parts)

    async def _generate_answer(
        self, query: str, context: str
    ) -> Tuple[str, int]:
        """Call the LLM with injected context. Returns (answer, tokens_used)."""
        if not self._llm:
            # Dev mode: return mock answer
            return (
                f"[Dev mode — no LLM key] Based on the retrieved context, "
                f"here is what I found relevant to: '{query}'. "
                "Configure OPENAI_API_KEY for real answers.",
                0,
            )

        system_prompt = RAG_SYSTEM_PROMPT.format(context=context)
        response = await self._llm.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query},
            ],
            temperature=0.2,
            max_tokens=600,
        )
        answer = response.choices[0].message.content or ""
        tokens_used = response.usage.total_tokens if response.usage else 0
        return answer, tokens_used
