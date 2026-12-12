from typing import Literal

from pydantic import BaseModel, ConfigDict


class StrictResponseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TaxonomyResponse(StrictResponseModel):
    api_version: str
    status: Literal["pending_dataset_audit"]
    intents: list[str]
    issue_categories: list[str]
    priority_levels: list[Literal["P1", "P2", "P3", "P4"]]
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
    status: Literal["not_trained", "trained", "registered"]
    available: bool


class ModelInfoResponse(StrictResponseModel):
    api_version: str
    inference_enabled: bool
    models: list[ModelSummary]
    note: str


class MetricsResponse(StrictResponseModel):
    status: Literal["not_evaluated"]
    models: list[dict[str, float | int | str]]
    note: str
