"""API route for standalone SupportIQ information extraction."""

from fastapi import APIRouter, Request

from app.schemas.extraction import ExtractionRequest, ExtractionResponse
from app.services.extraction_service import extract_information

router = APIRouter(tags=["Extraction"])


@router.post(
    "/extract",
    response_model=ExtractionResponse,
    summary="Extract business objects, structured slots, and textual signals",
    description=(
        "Runs deterministic dictionary and regex extraction over the supplied text. "
        "This endpoint does not classify intent or assign business priority."
    ),
)
async def extract_support_message(payload: ExtractionRequest, request: Request) -> ExtractionResponse:
    result = extract_information(payload.text)
    return ExtractionResponse(
        request_id=getattr(request.state, "request_id", "unavailable"),
        **result,
    )
