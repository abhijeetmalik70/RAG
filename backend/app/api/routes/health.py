"""
Health check routes - /api/health
"""

import time

from fastapi import APIRouter, Request

from app.models.schemas import ComponentHealth, HealthResponse, HealthStatus

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check(request: Request) -> HealthResponse:
    components: list[ComponentHealth] = []
    overall = HealthStatus.HEALTHY

    # Check vector store
    try:
        t0 = time.perf_counter()
        vs = request.app.state.vector_store
        count = vs.collection_count()
        latency = (time.perf_counter() - t0) * 1000
        components.append(
            ComponentHealth(
                name="vector_store",
                status=HealthStatus.HEALTHY,
                latency_ms=round(latency, 2),
                details=f"{count} chunks indexed",
            )
        )
    except Exception as exc:
        overall = HealthStatus.DEGRADED
        components.append(
            ComponentHealth(
                name="vector_store",
                status=HealthStatus.UNHEALTHY,
                details=str(exc),
            )
        )

    return HealthResponse(status=overall, components=components)
