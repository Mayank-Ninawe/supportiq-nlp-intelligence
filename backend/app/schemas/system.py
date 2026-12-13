from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictResponseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TaxonomyResponse(StrictResponseModel):
    api_version: str
    status: Literal["published", "not_available"]
    intents: list[str]
    issue_categories: list[str]
    priority_levels: list[Literal["P1", "P2", "P3", "P4"]]
    priority_policy_status: Literal["not_implemented", "implemented_v1"] = "not_implemented"
    note: str


class ExampleItem(StrictResponseModel):
    id: str
    title: str
    text: str
    is_synthetic: bool


class ExamplesResponse(StrictResponseModel):
    status: Literal["pending_curated_examples"]
    examples: list[ExampleItem]
    note: str


class ModelSummary(StrictResponseModel):
    id: Literal["tfidf", "distilbert"]
    name: str
    status: Literal["not_trained", "trained", "registered", "load_failed"]
    available: bool
    model_version: str | None = None
    device: Literal["cpu", "cuda"] | None = None
    error_code: str | None = None


class ModelInfoResponse(StrictResponseModel):
    api_version: str
    inference_enabled: bool
    models: list[ModelSummary]
    note: str


class MetricModelSummary(StrictResponseModel):
    id: Literal["tfidf", "distilbert"]
    macro_f1: float = Field(ge=0.0, le=1.0)


class MetricsResponse(StrictResponseModel):
    status: Literal["published", "not_available"]
    dataset_scope: Literal["synthetic_hybrid"]
    test_rows: int | None = None
    models: list[MetricModelSummary]
    model_selection_status: str
    production_model_selected: str | None = None
    note: str
    limitations: list[str]


class RuntimeHealthResponse(StrictResponseModel):
    api_version: str
    status: Literal["ready", "degraded", "unavailable"]
    inference_enabled: bool
    available_models: list[str]
    unavailable_models: list[str]
    note: str
