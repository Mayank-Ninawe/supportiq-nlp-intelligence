from fastapi import APIRouter, Request

from app.schemas.analysis import AnalysisRequest
from app.schemas.errors import APIErrorResponse
from app.schemas.inference import AnalysisResponse
from app.services.analysis_service import analyze_message

router = APIRouter(tags=["Analysis"])


@router.post(
    "/analyze",
    status_code=200,
    response_model=AnalysisResponse,
    summary="Classify a customer-support message",
    description=(
        "Runs the selected locally registered intent classifier(s). `both` requires both models. "
        "Only base intent classification is performed; extraction and business-priority rules are separate phases."
    ),
    responses={
        422: {"model": APIErrorResponse, "description": "Request validation failed."},
        503: {"model": APIErrorResponse, "description": "A requested model is unavailable or inference failed."},
    },
)
def analyze_message_route(payload: AnalysisRequest, request: Request) -> AnalysisResponse:
    request_id = getattr(request.state, "request_id", "unavailable")
    return analyze_message(payload, request_id)
