"""
Pydantic schemas for request and response validation.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


# ─── Enums ────────────────────────────────────────────────────────────────────

class SearchMode(str, Enum):
    SEMANTIC = "semantic"       # Pure vector similarity
    HYBRID = "hybrid"           # Vector + keyword BM25
    AGENT = "agent"             # Agentic multi-step reasoning


class DocumentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


# ─── Search ───────────────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000, description="User search query")
    mode: SearchMode = Field(default=SearchMode.HYBRID, description="Search mode")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of results to return")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="Metadata filters")
    include_context: bool = Field(default=True, description="Include retrieved context chunks")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "How does RAG improve LLM accuracy?",
                "mode": "hybrid",
                "top_k": 5,
            }
        }


class ContextChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    content: str
    score: float = Field(..., ge=0.0, le=1.0)
    metadata: Dict[str, Any] = {}


class SearchResult(BaseModel):
    query: str
    answer: str
    mode: SearchMode
    chunks: List[ContextChunk] = []
    reasoning_steps: Optional[List[str]] = None   # Agent mode only
    tokens_used: int = 0
    latency_ms: float
    request_id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ─── Documents ────────────────────────────────────────────────────────────────

class DocumentIngest(BaseModel):
    title: str = Field(..., min_length=1, max_length=512)
    content: str = Field(..., min_length=10)
    source: Optional[str] = None
    metadata: Dict[str, Any] = {}

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Introduction to RAG",
                "content": "Retrieval-Augmented Generation (RAG) is a technique...",
                "source": "https://example.com/rag-intro",
                "metadata": {"category": "AI", "author": "Jane Doe"},
            }
        }


class DocumentResponse(BaseModel):
    document_id: str
    title: str
    status: DocumentStatus
    chunk_count: int = 0
    source: Optional[str] = None
    metadata: Dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int


# ─── Health ───────────────────────────────────────────────────────────────────

class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ComponentHealth(BaseModel):
    name: str
    status: HealthStatus
    latency_ms: Optional[float] = None
    details: Optional[str] = None


class HealthResponse(BaseModel):
    status: HealthStatus
    version: str = "1.0.0"
    components: List[ComponentHealth] = []
    timestamp: datetime = Field(default_factory=datetime.utcnow)
