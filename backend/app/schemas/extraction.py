"""Pydantic contracts for deterministic SupportIQ information extraction."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExtractionSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExtractionRequest(ExtractionSchema):
    text: str = Field(min_length=1, max_length=5000)

    @field_validator("text")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must contain at least one non-whitespace character.")
        # Do not strip or normalize here: every returned span must index the exact input.
        return value


class BusinessObjectMatch(ExtractionSchema):
    entity_type: Literal["BUSINESS_OBJECT"] = "BUSINESS_OBJECT"
    canonical_value: str
    matched_text: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)


class StructuredSlotMatch(ExtractionSchema):
    slot_type: Literal["TRANSACTION_ID", "ORDER_ID", "INVOICE_ID", "AMOUNT", "DATE"]
    text: str
    normalized_value: str
    pattern_id: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)


class SignalMatch(ExtractionSchema):
    signal_code: str
    matched_text: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)


class ExtractionCounts(ExtractionSchema):
    business_objects: int = Field(ge=0)
    structured_slots: int = Field(ge=0)
    signals: int = Field(ge=0)


class ExtractionResponse(ExtractionSchema):
    request_id: str
    extractor_version: str
    result_scope: Literal["information_extraction_only"] = "information_extraction_only"
    offset_unit: Literal["unicode_codepoint"] = "unicode_codepoint"
    business_objects: list[BusinessObjectMatch]
    slots: list[StructuredSlotMatch]
    signals: list[SignalMatch]
    counts: ExtractionCounts
    warnings: list[str]
    status: Literal["success"] = "success"
    note: str
