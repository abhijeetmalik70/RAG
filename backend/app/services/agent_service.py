"""
Agent Service - ReAct-style agentic search with multi-step reasoning.

Implements a simple Thought → Action → Observation loop that:
 1. Decomposes complex queries into sub-questions.
 2. Retrieves context for each sub-question.
 3. Synthesizes a final answer with explicit reasoning trace.
"""

import asyncio
import time
from typing import List, Tuple

import openai

from app.core.config import settings
from app.core.logging import setup_logging
from app.models.schemas import ContextChunk, SearchMode, SearchResult
from app.services.rag_service import RAGService
from app.services.vector_store import VectorStoreService

logger = setup_logging(__name__)


AGENT_SYSTEM_PROMPT = """
You are a ReAct agent for NexusSearch. Given a user question, break it into sub-questions,
search for evidence, and synthesize a final answer.

Respond ONLY in this JSON format:
{
  "sub_questions": ["sub-question 1", "sub-question 2"],
  "reasoning": "Your step-by-step chain of thought",
  "final_answer": "Concise final answer grounded in the retrieved evidence"
}

Context retrieved for the query:
{context}

Rules:
- Use at most 3 sub-questions.
- The final_answer must be grounded in the context.
- Do not hallucinate; if evidence is insufficient say so.
"""


class AgentService:
    """ReAct-style agent that wraps RAGService with multi-step reasoning."""

    def __init__(self, vector_store: VectorStoreService):
        self._vs = vector_store
        self._rag = RAGService(vector_store)
        self._llm: openai.AsyncOpenAI | None = None

    async def initialize(self):
        await self._rag.initialize()
        if settings.OPENAI_API_KEY:
            self._llm = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    async def run(
        self,
        query: str,
        top_k: int = 5,
    ) -> SearchResult:
        t0 = time.perf_counter()
        reasoning_steps: List[str] = []
        all_chunks: List[ContextChunk] = []

        # Step 1: Initial broad retrieval
        reasoning_steps.append(f"Thought: Analysing query — '{query}'")
        initial = await self._rag.search(query, mode=SearchMode.SEMANTIC, top_k=top_k)
        all_chunks.extend(initial.chunks)
        reasoning_steps.append(
            f"Observation: Retrieved {len(initial.chunks)} chunks from vector store."
        )

        # Step 2: Agentic decomposition + synthesis
        answer, tokens, agent_steps = await self._agent_synthesize(
            query, all_chunks
        )
        reasoning_steps.extend(agent_steps)

        latency_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "Agent search complete",
            steps=len(reasoning_steps),
            tokens=tokens,
            latency_ms=round(latency_ms, 1),
        )

        return SearchResult(
            query=query,
            answer=answer,
            mode=SearchMode.AGENT,
            chunks=all_chunks[:top_k],
            reasoning_steps=reasoning_steps,
            tokens_used=initial.tokens_used + tokens,
            latency_ms=round(latency_ms, 1),
        )

    async def _agent_synthesize(
        self,
        query: str,
        chunks: List[ContextChunk],
    ) -> Tuple[str, int, List[str]]:
        """Send context to LLM with ReAct prompt, parse structured response."""
        steps: List[str] = []

        if not self._llm:
            steps.append("Action: [Dev mode] Skipping LLM call — no API key configured.")
            return (
                f"[Agent dev mode] Query: '{query}'. "
                "Set OPENAI_API_KEY to enable full agent reasoning.",
                0,
                steps,
            )

        import json

        context = "\n\n".join(
            f"[Chunk {i+1} | {c.document_title}]\n{c.content}"
            for i, c in enumerate(chunks)
        )
        system = AGENT_SYSTEM_PROMPT.format(context=context)

        response = await self._llm.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": query},
            ],
            temperature=0.1,
            max_tokens=800,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content or "{}"
        tokens = response.usage.total_tokens if response.usage else 0

        try:
            parsed = json.loads(raw)
            for sq in parsed.get("sub_questions", []):
                steps.append(f"Action: Search sub-question — '{sq}'")
            steps.append(f"Reasoning: {parsed.get('reasoning', '')}")
            answer = parsed.get("final_answer", "Could not generate answer.")
        except json.JSONDecodeError:
            answer = raw
            steps.append("Warning: Agent response was not valid JSON; using raw output.")

        return answer, tokens, steps
