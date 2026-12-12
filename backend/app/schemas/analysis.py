from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ModelSelection = Literal["tfidf", "distilbert", "both"]
DecisionModel = Literal["tfidf", "distilbert"]


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    text: str = Field(
        ...,
        min_length=12,
        max_length=5000,
        description="Original customer-support message (12–5,000 characters).",
        examples=[
            "I was charged twice for the same order and one payment is still pending."
        ],
    )
    model: ModelSelection = Field(
        default="both",
        description="Classifier to run: TF-IDF, DistilBERT, or both.",
    )
    decision_model: DecisionModel | None = Field(
        default=None,
        description=(
            "Optional classifier whose base prediction should drive downstream "
            "refinement when model='both'."
        ),
    )

    @model_validator(mode="after")
    def validate_decision_model(self):
        if self.model != "both" and self.decision_model is not None:
            raise ValueError("decision_model is only valid when model='both'.")
        return self
