from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live", summary="Liveness probe")
async def health_live():
    return {
        "status": "alive",
        "service": "SupportIQ API",
    }


@router.get("/ready", summary="Readiness probe")
async def health_ready():
    # The API is ready to serve metadata and validation requests.
    # Analysis remains unavailable until a trained model is registered.
    return {
        "status": "ready",
        "service": "SupportIQ API",
        "api_version": "v1",
        "capabilities": {
            "metadata": True,
            "analysis": False,
        },
        "analysis_status": "not_configured",
    }
