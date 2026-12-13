from fastapi import APIRouter

from app.services.model_registry import get_model_registry

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live", summary="Liveness probe")
async def health_live():
    return {
        "status": "alive",
        "service": "SupportIQ API",
    }


@router.get("/ready", summary="Readiness probe")
def health_ready():
    # The API remains ready for metadata/validation even if a model is absent.
    # The analysis capability is reported from actual local model load status.
    statuses = get_model_registry().get_model_status(load=True)
    available = [item["id"] for item in statuses if item["available"]]
    if len(available) == 2:
        analysis_status = "ready"
    elif available:
        analysis_status = "degraded"
    else:
        analysis_status = "not_configured"

    return {
        "status": "ready",
        "service": "SupportIQ API",
        "api_version": "v1",
        "capabilities": {
            "metadata": True,
            "analysis": bool(available),
        },
        "analysis_status": analysis_status,
        "available_models": available,
    }
