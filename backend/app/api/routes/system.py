from fastapi import APIRouter

from app.schemas.system import (
    ExamplesResponse,
    MetricsResponse,
    ModelInfoResponse,
    ModelSummary,
    TaxonomyResponse,
)

router = APIRouter(tags=["System"])


@router.get("/taxonomy", response_model=TaxonomyResponse)
async def get_taxonomy():
    # Intent/category labels are intentionally empty until the selected
    # dataset has been downloaded and audited.
    return TaxonomyResponse(
        api_version="v1",
        status="pending_dataset_audit",
        intents=[],
        issue_categories=[],
        priority_levels=["P1", "P2", "P3", "P4"],
        note=(
            "Intent labels and issue categories will be published only after "
            "the selected dataset has been inspected."
        ),
    )


@router.get("/examples", response_model=ExamplesResponse)
async def get_examples():
    # No examples are published by this endpoint yet. The frontend's current
    # local sample tickets are not represented as dataset-backed examples.
    return ExamplesResponse(
        status="pending_curated_examples",
        examples=[],
        note="Curated API examples will be added after dataset review.",
    )


@router.get("/model-info", response_model=ModelInfoResponse)
async def get_model_info():
    return ModelInfoResponse(
        api_version="v1",
        inference_enabled=False,
        models=[
            ModelSummary(
                id="tfidf",
                name="TF-IDF + Logistic Regression",
                status="not_trained",
                available=False,
            ),
            ModelSummary(
                id="distilbert",
                name="Fine-tuned DistilBERT",
                status="not_trained",
                available=False,
            ),
        ],
        note="No trained model artifact is registered for inference yet.",
    )


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    return MetricsResponse(
        status="not_evaluated",
        models=[],
        note=(
            "Evaluation metrics will appear after reproducible test-set "
            "evaluation has been completed."
        ),
    )
