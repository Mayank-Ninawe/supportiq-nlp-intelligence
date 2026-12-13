"""Strict API contracts for SupportIQ Phase 12 business decisions."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.analysis import DecisionModel, ModelSelection
from app.schemas.extraction import (
    BusinessObjectMatch,
    ExtractionCounts,
    SignalMatch,
    StructuredSlotMatch,
)
from app.schemas.inference import ModelPrediction


class DecisionSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DecisionRequest(DecisionSchema):
    # Keep the user's exact string so Phase 11 Unicode-codepoint offsets stay valid.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

    text: str = Field(min_length=12, max_length=5000)
    model: ModelSelection = "both"
    decision_model: DecisionModel | None = None

    @field_validator("text")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must contain at least one non-whitespace character.")
        return value

    @model_validator(mode="after")
    def validate_decision_model(self):
        if self.model != "both" and self.decision_model is not None:
            raise ValueError("decision_model is only valid when model='both'.")
        return self


class DecisionSignalAssessment(DecisionSchema):
    signal_code: str
    matched_text: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    status: Literal["active", "negated", "resolved"]
    status_reason: str


class DecisionReason(DecisionSchema):
    code: str
    message: str


class DecisionExtractionEvidence(DecisionSchema):
    business_objects: list[BusinessObjectMatch]
    slots: list[StructuredSlotMatch]
    signals: list[SignalMatch]
    counts: ExtractionCounts


class PriorityRuleDefinition(DecisionSchema):
    rule_id: str
    priority: Literal["P1", "P2", "P3", "P4"]
    title: str
    description: str


class DecisionPolicyResponse(DecisionSchema):
    policy_version: str
    taxonomy_version: str
    issue_categories: list[str]
    category_descriptions: dict[str, str]
    intent_to_category: dict[str, str]
    priority_rules: list[PriorityRuleDefinition]
    needs_review_rules: list[str]
    score_semantics: Literal["uncalibrated_probability"] = "uncalibrated_probability"
    note: str


class BusinessDecisionResponse(DecisionSchema):
    request_id: str
    policy_version: str
    taxonomy_version: str
    model_results: dict[str, ModelPrediction]
    model_agreement: Literal["single_model", "agreement", "disagreement"]
    selected_model: Literal["tfidf", "distilbert", "consensus"] | None
    base_intent: str | None
    refined_intent: str | None
    final_intent: str | None
    issue_category: str | None
    refinement_rule_id: str | None
    refinement_explanation: str
    signal_assessments: list[DecisionSignalAssessment]
    extraction: DecisionExtractionEvidence
    ranking_margin: float | None = Field(default=None, ge=0.0, le=1.0)
    ranking_margin_semantics: str
    priority: Literal["P1", "P2", "P3", "P4"]
    priority_rule_id: str
    priority_explanation: str
    priority_evidence: list[DecisionSignalAssessment]
    decision_reasons: list[DecisionReason]
    needs_review: bool
    needs_review_reasons: list[str]
    decision_status: Literal["classified", "needs_review", "unresolved"]
    result_scope: Literal["business_intelligence_decision"] = "business_intelligence_decision"
    status: Literal["success"] = "success"
    note: str
