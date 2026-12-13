from app.core.errors import SupportIQAPIError
from app.schemas.analysis import AnalysisRequest
from app.schemas.inference import AnalysisResponse
from app.services.model_registry import (
    ModelInferenceError,
    ModelUnavailableError,
    get_model_registry,
)


def analyze_message(payload: AnalysisRequest, request_id: str) -> AnalysisResponse:
    """Run the explicitly requested local classifier(s), without business-rule claims."""
    registry = get_model_registry()
    try:
        model_results = registry.predict_many(payload.text, payload.model, top_k=5)
    except ModelUnavailableError as exc:
        raise SupportIQAPIError(
            status_code=503,
            code="MODEL_NOT_AVAILABLE",
            message="One or more requested model artifacts are not available for inference.",
            details={
                "requested_models": ["tfidf", "distilbert"] if payload.model == "both" else [payload.model],
                "unavailable_models": exc.unavailable_models,
                "error_codes": exc.error_codes,
            },
        ) from exc
    except ModelInferenceError as exc:
        raise SupportIQAPIError(
            status_code=503,
            code="MODEL_INFERENCE_FAILED",
            message="The requested model could not complete inference.",
            details={"model_id": exc.model_id},
        ) from exc

    return AnalysisResponse(
        request_id=request_id,
        model_results=model_results,
        decision_model_requested=payload.decision_model,
        decision_model_applied=False,
    )
