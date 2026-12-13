"""API routes for SupportIQ's explainable business-intelligence decision layer."""

from fastapi import APIRouter, Request

from app.schemas.decision import BusinessDecisionResponse, DecisionPolicyResponse, DecisionRequest
from app.services.decision_service import get_decision_policy, make_business_decision

router = APIRouter(tags=["Business Intelligence"])


@router.post(
    "/decide",
    response_model=BusinessDecisionResponse,
    summary="Run intent refinement, category mapping, priority policy, and review checks",
    description=(
        "Combines the selected local intent classifier with Phase 11 extraction evidence and "
        "versioned deterministic policy rules. No automatic customer action is executed."
    ),
)
def decide_support_message(payload: DecisionRequest, request: Request) -> BusinessDecisionResponse:
    request_id = getattr(request.state, "request_id", "unavailable")
    return make_business_decision(payload, request_id)


@router.get(
    "/decision-policy",
    response_model=DecisionPolicyResponse,
    summary="Read the active SupportIQ category and priority policy",
)
def read_decision_policy() -> DecisionPolicyResponse:
    return DecisionPolicyResponse(**get_decision_policy())
