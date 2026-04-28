"""
Documents API routes - /api/v1/documents
"""

import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, Query, status

from app.core.logging import setup_logging
from app.models.schemas import (
    DocumentIngest,
    DocumentListResponse,
    DocumentResponse,
    DocumentStatus,
)
from app.services.rag_service import RAGService

router = APIRouter()
logger = setup_logging(__name__)

# In-memory document registry (replace with a DB like PostgreSQL in production)
_DOCUMENT_REGISTRY: dict[str, DocumentResponse] = {}


@router.post(
    "/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a document into the search index",
)
async def ingest_document(
    body: DocumentIngest,
    request: Request,
) -> DocumentResponse:
    doc_id = str(uuid.uuid4())
    doc = DocumentResponse(
        document_id=doc_id,
        title=body.title,
        status=DocumentStatus.PROCESSING,
        source=body.source,
        metadata=body.metadata,
    )
    _DOCUMENT_REGISTRY[doc_id] = doc

    try:
        vs = request.app.state.vector_store
        chunks = RAGService.chunk_text(body.content)

        count = await vs.add_chunks(
            chunks=chunks,
            document_id=doc_id,
            document_title=body.title,
            metadata=body.metadata,
        )

        doc.status = DocumentStatus.INDEXED
        doc.chunk_count = count
        logger.info("Document indexed", doc_id=doc_id, chunks=count, title=body.title)

    except Exception as exc:
        doc.status = DocumentStatus.FAILED
        logger.error("Document ingestion failed", doc_id=doc_id, error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ingestion failed: {exc}",
        ) from exc

    return doc


@router.get(
    "/documents",
    response_model=DocumentListResponse,
    summary="List all indexed documents",
)
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[DocumentStatus] = Query(default=None, alias="status"),
) -> DocumentListResponse:
    docs = list(_DOCUMENT_REGISTRY.values())
    if status_filter:
        docs = [d for d in docs if d.status == status_filter]

    total = len(docs)
    start = (page - 1) * page_size
    return DocumentListResponse(
        documents=docs[start : start + page_size],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    summary="Get a document by ID",
)
async def get_document(document_id: str) -> DocumentResponse:
    doc = _DOCUMENT_REGISTRY.get(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document and its chunks",
)
async def delete_document(document_id: str, request: Request):
    if document_id not in _DOCUMENT_REGISTRY:
        raise HTTPException(status_code=404, detail="Document not found")

    vs = request.app.state.vector_store
    await vs.delete_document(document_id)
    del _DOCUMENT_REGISTRY[document_id]
    logger.info("Document deleted", doc_id=document_id)
