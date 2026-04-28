"""
Tests for NexusSearch backend.
Run with: pytest tests/ -v
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.models.schemas import SearchMode, SearchRequest
from app.services.rag_service import RAGService
from app.services.embedding_service import EmbeddingService


# ─── Embedding Service ────────────────────────────────────────────────────────

class TestEmbeddingService:
    def test_mock_embedding_returns_correct_dimension(self):
        svc = EmbeddingService()
        vec = svc._mock_embedding("hello world")
        assert len(vec) == svc.dimension

    def test_mock_embedding_is_normalized(self):
        svc = EmbeddingService()
        vec = svc._mock_embedding("test text")
        norm = sum(x**2 for x in vec) ** 0.5
        assert abs(norm - 1.0) < 1e-5

    def test_mock_embedding_deterministic(self):
        svc = EmbeddingService()
        v1 = svc._mock_embedding("same text")
        v2 = svc._mock_embedding("same text")
        assert v1 == v2

    def test_mock_embedding_different_for_different_texts(self):
        svc = EmbeddingService()
        v1 = svc._mock_embedding("text one")
        v2 = svc._mock_embedding("text two")
        assert v1 != v2


# ─── RAG Service: Chunking ────────────────────────────────────────────────────

class TestRAGChunking:
    def test_short_text_returns_single_chunk(self):
        text = "Short text that fits in one chunk."
        chunks = RAGService.chunk_text(text, chunk_size=100, overlap=10)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_long_text_splits_into_multiple_chunks(self):
        words = ["word"] * 1200
        text = " ".join(words)
        chunks = RAGService.chunk_text(text, chunk_size=512, overlap=64)
        assert len(chunks) > 1

    def test_chunks_have_overlap(self):
        words = [f"w{i}" for i in range(600)]
        text = " ".join(words)
        chunks = RAGService.chunk_text(text, chunk_size=300, overlap=50)
        # Each chunk except first should share content with previous
        assert len(chunks) >= 2
        first_chunk_words = set(chunks[0].split())
        second_chunk_words = set(chunks[1].split())
        overlap_words = first_chunk_words & second_chunk_words
        assert len(overlap_words) > 0

    def test_empty_string_returns_single_chunk(self):
        chunks = RAGService.chunk_text("")
        assert chunks == [""]

    def test_chunk_size_respected(self):
        words = [f"w{i}" for i in range(1000)]
        text = " ".join(words)
        chunks = RAGService.chunk_text(text, chunk_size=100, overlap=10)
        for chunk in chunks:
            assert len(chunk.split()) <= 100


# ─── RAG Service: Answer Generation ──────────────────────────────────────────

class TestRAGService:
    @pytest.mark.asyncio
    async def test_dev_mode_returns_mock_answer(self):
        mock_vs = MagicMock()
        mock_vs.query = AsyncMock(return_value=[
            ("RAG improves accuracy by grounding LLM output.", 0.9, {
                "document_id": "doc1",
                "document_title": "RAG Overview",
                "chunk_index": 0,
            })
        ])
        mock_vs.collection_count = MagicMock(return_value=1)

        svc = RAGService(mock_vs)
        await svc.initialize()  # No API key → dev mode

        result = await svc.search("What is RAG?", mode=SearchMode.SEMANTIC, top_k=3)

        assert result.query == "What is RAG?"
        assert result.answer  # Non-empty
        assert len(result.chunks) >= 1
        assert result.latency_ms > 0

    @pytest.mark.asyncio
    async def test_context_chunk_scores_in_range(self):
        mock_vs = MagicMock()
        mock_vs.query = AsyncMock(return_value=[
            ("Some content.", 0.85, {"document_id": "d1", "document_title": "T", "chunk_index": 0}),
            ("Other content.", 0.50, {"document_id": "d1", "document_title": "T", "chunk_index": 1}),
        ])

        svc = RAGService(mock_vs)
        await svc.initialize()
        result = await svc.search("query", top_k=2)

        for chunk in result.chunks:
            assert 0.0 <= chunk.score <= 1.0


# ─── Schema Validation ────────────────────────────────────────────────────────

class TestSchemas:
    def test_search_request_defaults(self):
        req = SearchRequest(query="hello")
        assert req.mode == SearchMode.HYBRID
        assert req.top_k == 5

    def test_search_request_validates_query_length(self):
        import pytest
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SearchRequest(query="")  # min_length=1

    def test_search_request_validates_top_k_range(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SearchRequest(query="test", top_k=0)  # ge=1
