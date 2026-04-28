"""
Embedding Service - generates vector embeddings for text chunks.
Uses OpenAI text-embedding-3-small by default; swappable to local models.
"""

import asyncio
from typing import List

import openai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import setup_logging

logger = setup_logging(__name__)


class EmbeddingService:
    """Async wrapper around OpenAI embeddings with retry logic."""

    def __init__(self):
        self._client: openai.AsyncOpenAI | None = None
        self._model = settings.OPENAI_EMBEDDING_MODEL
        self._dimension = settings.EMBEDDING_DIMENSION

    async def initialize(self):
        if settings.OPENAI_API_KEY:
            self._client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            logger.info("EmbeddingService initialized with OpenAI", model=self._model)
        else:
            logger.warning(
                "No OPENAI_API_KEY found — using mock embeddings (dev mode)"
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def embed_text(self, text: str) -> List[float]:
        """Embed a single text string."""
        if not self._client:
            return self._mock_embedding(text)

        response = await self._client.embeddings.create(
            input=text,
            model=self._model,
        )
        return response.data[0].embedding

    async def embed_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        """Embed multiple texts in batches."""
        if not self._client:
            return [self._mock_embedding(t) for t in texts]

        results: List[List[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            response = await self._client.embeddings.create(
                input=batch,
                model=self._model,
            )
            results.extend([item.embedding for item in response.data])
            # Respect rate limits
            if i + batch_size < len(texts):
                await asyncio.sleep(0.1)

        logger.info("Batch embedding complete", count=len(texts))
        return results

    def _mock_embedding(self, text: str) -> List[float]:
        """Deterministic mock embedding for dev/testing (no API key required)."""
        import hashlib
        seed = int(hashlib.md5(text.encode()).hexdigest(), 16) % (2**32)
        import random
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(self._dimension)]
        # L2-normalize
        norm = sum(x**2 for x in vec) ** 0.5
        return [x / norm for x in vec]

    @property
    def dimension(self) -> int:
        return self._dimension
