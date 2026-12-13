\
"""Read-only API capability inventory for the SupportIQ backend."""

from fastapi import APIRouter

from app.schemas.capabilities import (
    CapabilitiesResponse,
    CapabilityModelProvider,
    CapabilityModule,
    EndpointDescriptor,
)
from app.services.decision_service import get_decision_policy
from app.services.extraction_service import EXTRACTOR_VERSION
from app.services.model_registry import get_model_registry

router = APIRouter(tags=["Capabilities"])

_ENDPOINTS = [
    EndpointDescriptor(method="GET", path="/health/live", module_id="platform", purpose="Process liveness probe."),
    EndpointDescriptor(method="GET", path="/health/ready", module_id="platform", purpose="API metadata and model readiness probe."),
    EndpointDescriptor(method="GET", path="/api/v1/health", module_id="intent_classification", purpose="Runtime model availability."),
    EndpointDescriptor(method="GET", path="/api/v1/model-info", module_id="intent_classification", purpose="Loaded local model provider details."),
    EndpointDescriptor(method="POST", path="/api/v1/analyze", module_id="intent_classification", purpose="Intent classification using the selected local model provider(s)."),
    EndpointDescriptor(method="POST", path="/api/v1/extract", module_id="information_extraction", purpose="Rule-based business-object, slot, and signal extraction."),
    EndpointDescriptor(method="POST", path="/api/v1/decide", module_id="business_intelligence", purpose="Full classifier, extraction, refinement, category, priority, and review orchestration."),
    EndpointDescriptor(method="GET", path="/api/v1/decision-policy", module_id="business_intelligence", purpose="Versioned category and priority policy."),
    EndpointDescriptor(method="GET", path="/api/v1/taxonomy", module_id="business_intelligence", purpose="Intent and issue-category taxonomy."),
    EndpointDescriptor(method="GET", path="/api/v1/metrics", module_id="evaluation", purpose="Published Phase 10 evaluation evidence."),
    EndpointDescriptor(method="GET", path="/api/v1/examples", module_id="examples", purpose="Curated example-ticket catalogue status."),
    EndpointDescriptor(method="GET", path="/api/v1/capabilities", module_id="platform", purpose="Read-only backend module and endpoint inventory."),
]


@router.get(
    "/capabilities",
    response_model=CapabilitiesResponse,
    summary="Inspect SupportIQ backend modules, model providers, and API endpoints",
    description=(
        "Read-only runtime inventory. It reports the available model providers and versioned local services; "
        "it does not select a production model or execute a customer action."
    ),
)
def get_capabilities() -> CapabilitiesResponse:
    statuses = get_model_registry().get_model_status(load=True)
    providers = [CapabilityModelProvider(
        model_id=item["id"],
        name=item["name"],
        status=item["status"],
        available=item["available"],
        model_version=item.get("model_version"),
        device=item.get("device"),
        error_code=item.get("error_code"),
    ) for item in statuses]
    available = [item.model_id for item in providers if item.available]
    unavailable = [item.model_id for item in providers if not item.available]
    if len(available) == len(providers) and providers:
        inference_status = "ready"
    elif available:
        inference_status = "degraded"
    else:
        inference_status = "unavailable"

    policy = get_decision_policy()
    modules = [
        CapabilityModule(
            module_id="intent_classification",
            status=inference_status,
            version=None,
            details=[
                f"Available providers: {', '.join(available) if available else 'none'}.",
                f"Unavailable providers: {', '.join(unavailable) if unavailable else 'none'}.",
                "Model scores are uncalibrated; no production winner is selected.",
            ],
        ),
        CapabilityModule(
            module_id="information_extraction",
            status="active",
            version=EXTRACTOR_VERSION,
            details=["Deterministic rule-based extraction; original input spans are preserved."],
        ),
        CapabilityModule(
            module_id="business_intelligence",
            status="active",
            version=policy["policy_version"],
            details=[
                f"Taxonomy version: {policy['taxonomy_version']}.",
                "Priority and category policies are manually authored and require domain-owner validation.",
                "No automatic account, payment, ticket, or customer action is executed.",
            ],
        ),
    ]
    return CapabilitiesResponse(
        inference_status=inference_status,
        modules=modules,
        model_providers=providers,
        endpoints=_ENDPOINTS,
        policy_version=policy["policy_version"],
        taxonomy_version=policy["taxonomy_version"],
        extractor_version=EXTRACTOR_VERSION,
        production_model_selected=None,
        note=(
            "The API process is ready independently of model availability. Extraction and business-policy modules "
            "are locally available; classifier availability is reported separately. No production model is selected."
        ),
    )
