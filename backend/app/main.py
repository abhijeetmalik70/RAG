"""
NexusSearch - AI-Powered RAG Search Engine
Main FastAPI application entry point.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api.routes import search, documents, health
from app.core.config import settings
from app.core.logging import setup_logging
from app.services.vector_store import VectorStoreService

logger = setup_logging(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info("🚀 Starting NexusSearch API...")
    vector_store = VectorStoreService()
    await vector_store.initialize()
    app.state.vector_store = vector_store
    logger.info("✅ Vector store initialized")
    yield
    logger.info("🛑 Shutting down NexusSearch API...")
    await vector_store.close()


app = FastAPI(
    title="NexusSearch API",
    description="AI-Powered RAG Search Engine with agent-based reasoning",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Routers
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(search.router, prefix="/api/v1", tags=["search"])
app.include_router(documents.router, prefix="/api/v1", tags=["documents"])


@app.get("/")
async def root():
    return {
        "service": "NexusSearch",
        "version": "1.0.0",
        "docs": "/api/docs",
    }
