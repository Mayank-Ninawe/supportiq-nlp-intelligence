from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InferenceResponseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TopKPrediction(InferenceResponseModel):
    intent: str
    score: float = Field(ge=0.0, le=1.0)


class ModelPrediction(InferenceResponseModel):
    model_version: str
    intent: str
    score: float | None = Field(default=None, ge=0.0, le=1.0)
    score_semantics: Literal["uncalibrated_probability", "unavailable"]
    top_k: list[TopKPrediction]
    latency_ms: float = Field(ge=0.0)
    device: Literal["cpu", "cuda"]


class AnalysisResponse(InferenceResponseModel):
    request_id: str
    model_results: dict[str, ModelPrediction]
    decision_model_requested: Literal["tfidf", "distilbert"] | None = None
    decision_model_applied: bool = False
    result_scope: Literal["intent_classification_only"] = "intent_classification_only"
    status: Literal["success"] = "success"
    note: str = (
        "Only base intent classification is active. Entity extraction, intent refinement, "
        "category assignment and priority rules are not executed by this endpoint."
    )
