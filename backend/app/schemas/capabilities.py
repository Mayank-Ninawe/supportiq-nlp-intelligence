\
"""Typed service-capability contract for the SupportIQ FastAPI backend."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class CapabilitySchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CapabilityModule(CapabilitySchema):
    module_id: Literal["intent_classification", "information_extraction", "business_intelligence"]
    status: Literal["ready", "degraded", "unavailable", "active"]
    version: str | None = None
    details: list[str]


class CapabilityModelProvider(CapabilitySchema):
    model_id: Literal["tfidf", "distilbert"]
    name: str
    status: Literal["not_trained", "trained", "registered", "load_failed"]
    available: bool
    model_version: str | None = None
    device: Literal["cpu", "cuda"] | None = None
    error_code: str | None = None


class EndpointDescriptor(CapabilitySchema):
    method: Literal["GET", "POST"]
    path: str
    module_id: str
    purpose: str


class CapabilitiesResponse(CapabilitySchema):
    api_version: Literal["v1"] = "v1"
    service: Literal["SupportIQ API"] = "SupportIQ API"
    service_status: Literal["ready"] = "ready"
    inference_status: Literal["ready", "degraded", "unavailable"]
    modules: list[CapabilityModule]
    model_providers: list[CapabilityModelProvider]
    endpoints: list[EndpointDescriptor]
    policy_version: str
    taxonomy_version: str
    extractor_version: str
    production_model_selected: None = None
    note: str
