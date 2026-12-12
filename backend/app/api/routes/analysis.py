from fastapi import APIRouter

from app.schemas.analysis import AnalysisRequest
from app.schemas.errors import APIErrorResponse
from app.services.analysis_service import ensure_analysis_available

router = APIRouter(tags=["Analysis"])


@router.post(
    "/analyze",
    status_code=200,
    response_model=None,
    summary="Analyze a customer-support message",
    description=(
        "Accepts and validates an analysis request. Inference is deliberately "
        "disabled until a trained and registered model is available."
    ),
    responses={
        422: {"model": APIErrorResponse, "description": "Request validation failed."},
        503: {"model": APIErrorResponse, "description": "Analysis pipeline is not configured."},
    },
)
async def analyze_message(payload: AnalysisRequest):
    ensure_analysis_available(payload)
