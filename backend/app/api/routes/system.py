from fastapi import APIRouter

from app.schemas.system import (
    ExamplesResponse,
    MetricsResponse,
    ModelInfoResponse,
    ModelSummary,
    RuntimeHealthResponse,
    TaxonomyResponse,
)
from app.services.metrics_service import get_metrics_summary
from app.services.decision_service import get_decision_policy
from app.services.model_registry import get_model_registry

router = APIRouter(tags=["System"])


@router.get("/health", response_model=RuntimeHealthResponse)
def get_runtime_health() -> RuntimeHealthResponse:
    statuses = get_model_registry().get_model_status(load=True)
    available = [item["id"] for item in statuses if item["available"]]
    unavailable = [item["id"] for item in statuses if not item["available"]]
    if len(available) == 2:
        state = "ready"
    elif available:
        state = "degraded"
    else:
        state = "unavailable"
    return RuntimeHealthResponse(
        api_version="v1",
        status=state,
        inference_enabled=bool(available),
        available_models=available,
        unavailable_models=unavailable,
        note=(
            "Model availability is reported from local artifacts. The API remains live when a model is unavailable; "
            "requests for that model return a structured 503 error."
        ),
    )


@router.get("/taxonomy", response_model=TaxonomyResponse)
def get_taxonomy() -> TaxonomyResponse:
    intents = get_model_registry().get_intents()
    policy = get_decision_policy()
    return TaxonomyResponse(
        api_version="v1",
        status="published" if intents else "not_available",
        intents=intents,
        issue_categories=policy["issue_categories"],
        priority_levels=["P1", "P2", "P3", "P4"],
        priority_policy_status="implemented_v1",
        note=(
            "Intent labels are read from the trained model artifact. Issue categories and priority levels come from "
            "the manually authored SupportIQ business-policy v1 mapping; this is not a learned category model "
            "or a verified production taxonomy. No automatic business action is executed."
            if intents
            else "No local trained model artifact was available to publish intent labels; the versioned policy remains readable at /api/v1/decision-policy."
        ),
    )


@router.get("/examples", response_model=ExamplesResponse)
def get_examples() -> ExamplesResponse:
    return ExamplesResponse(
        status="pending_curated_examples",
        examples=[],
        note="Curated API examples will be added after separate example review.",
    )


@router.get("/model-info", response_model=ModelInfoResponse)
def get_model_info() -> ModelInfoResponse:
    statuses = get_model_registry().get_model_status(load=True)
    models = [ModelSummary(**item) for item in statuses]
    available = sum(1 for item in statuses if item["available"])
    return ModelInfoResponse(
        api_version="v1",
        inference_enabled=available > 0,
        models=models,
        note=(
            f"{available} of {len(statuses)} local model providers are loaded. No production winner is selected."
        ),
    )


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics() -> MetricsResponse:
    try:
        payload = get_metrics_summary()
    except RuntimeError as exc:
        # The shared error handler returns a safe message and request id.
        from app.core.errors import SupportIQAPIError

        raise SupportIQAPIError(
            status_code=503,
            code="METRICS_UNAVAILABLE",
            message="The published evaluation summary could not be read.",
            details={"reason": "invalid_or_unreadable_summary"},
        ) from exc
    return MetricsResponse(**payload)
