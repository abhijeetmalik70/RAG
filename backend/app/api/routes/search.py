"""
Search API routes - /api/v1/search
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.logging import setup_logging
from app.models.schemas import SearchMode, SearchRequest, SearchResult
from app.services.agent_service import AgentService
from app.services.rag_service import RAGService

router = APIRouter()
logger = setup_logging(__name__)


def get_rag_service(request: Request) -> RAGService:
    vs = request.app.state.vector_store
    svc = RAGService(vs)
    return svc


def get_agent_service(request: Request) -> AgentService:
    vs = request.app.state.vector_store
    svc = AgentService(vs)
    return svc


@router.post(
    "/search",
    response_model=SearchResult,
    summary="Semantic / hybrid / agent search",
    description="""
    Execute a search query over indexed documents.

    **Modes:**
    - `semantic` — pure vector similarity search
    - `hybrid` — combines vector similarity + keyword matching
    - `agent` — multi-step ReAct agent with explicit reasoning trace
    """,
)
async def search(
    body: SearchRequest,
    request: Request,
) -> SearchResult:
    vs = request.app.state.vector_store

    if vs.collection_count() == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No documents indexed yet. Please ingest documents first.",
        )

    try:
        if body.mode == SearchMode.AGENT:
            svc = AgentService(vs)
            await svc.initialize()
            return await svc.run(query=body.query, top_k=body.top_k)
        else:
            svc = RAGService(vs)
            await svc.initialize()
            return await svc.search(
                query=body.query,
                mode=body.mode,
                top_k=body.top_k,
                filters=body.filters,
            )
    except Exception as exc:
        logger.error("Search failed", error=str(exc), query=body.query)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {exc}",
        ) from exc
