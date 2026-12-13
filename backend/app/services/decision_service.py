"""Deterministic, explainable SupportIQ business-intelligence policy engine.

Intent category assignments and priority rules are hand-authored policy v1. They
are not learned labels, calibrated risk probabilities, or automatic actions.
"""

from __future__ import annotations

import re
from typing import Any

from app.core.errors import SupportIQAPIError
from app.schemas.decision import (
    BusinessDecisionResponse,
    DecisionExtractionEvidence,
    DecisionReason,
    DecisionRequest,
    DecisionSignalAssessment,
    PriorityRuleDefinition,
)
from app.schemas.extraction import ExtractionCounts
from app.schemas.inference import ModelPrediction
from app.services.extraction_service import extract_information
from app.services.model_registry import (
    ModelInferenceError,
    ModelUnavailableError,
    get_model_registry,
)

POLICY_VERSION = "business-policy-v1.0.0"
TAXONOMY_VERSION = "support-categories-v1.0.0"
RANKING_MARGIN_REVIEW_THRESHOLD = 0.05

CATEGORY_DESCRIPTIONS: dict[str, str] = {
    "ACCOUNT_MANAGEMENT": "Creating, editing, switching, or deleting a customer account.",
    "ACCOUNT_ACCESS": "Login, password recovery, and account registration access problems.",
    "ORDER_MANAGEMENT": "Placing or changing an order.",
    "ORDER_CANCELLATION": "Cancelling an order and checking cancellation fees.",
    "ORDER_TRACKING": "Checking the progress or current status of an order.",
    "DELIVERY_AND_ADDRESS": "Delivery options, delivery timing, and shipping-address setup or changes.",
    "PAYMENT": "Payment methods and payment-processing issues.",
    "REFUND": "Refund policy, refund requests, and refund tracking.",
    "INVOICE": "Checking or retrieving invoices.",
    "CUSTOMER_RELATIONS": "Customer-service contact, human-agent requests, complaints, and reviews.",
    "NEWSLETTER": "Newsletter subscription preferences.",
}

# This is a manually authored SupportIQ business taxonomy. It is intentionally
# not represented as a recovered ground-truth category label from the model.
INTENT_TO_CATEGORY: dict[str, str] = {
    "create_account": "ACCOUNT_MANAGEMENT",
    "delete_account": "ACCOUNT_MANAGEMENT",
    "edit_account": "ACCOUNT_MANAGEMENT",
    "switch_account": "ACCOUNT_MANAGEMENT",
    "recover_password": "ACCOUNT_ACCESS",
    "registration_problems": "ACCOUNT_ACCESS",
    "place_order": "ORDER_MANAGEMENT",
    "change_order": "ORDER_MANAGEMENT",
    "cancel_order": "ORDER_CANCELLATION",
    "check_cancellation_fee": "ORDER_CANCELLATION",
    "track_order": "ORDER_TRACKING",
    "delivery_options": "DELIVERY_AND_ADDRESS",
    "delivery_period": "DELIVERY_AND_ADDRESS",
    "change_shipping_address": "DELIVERY_AND_ADDRESS",
    "set_up_shipping_address": "DELIVERY_AND_ADDRESS",
    "check_payment_methods": "PAYMENT",
    "payment_issue": "PAYMENT",
    "check_refund_policy": "REFUND",
    "get_refund": "REFUND",
    "track_refund": "REFUND",
    "check_invoice": "INVOICE",
    "get_invoice": "INVOICE",
    "complaint": "CUSTOMER_RELATIONS",
    "contact_customer_service": "CUSTOMER_RELATIONS",
    "contact_human_agent": "CUSTOMER_RELATIONS",
    "review": "CUSTOMER_RELATIONS",
    "newsletter_subscription": "NEWSLETTER",
}

REFINEMENT_TARGETS: dict[str, tuple[str, str]] = {
    "DUPLICATE_CHARGE": ("payment_issue", "A duplicate-charge phrase supports the payment-issue intent."),
    "PAYMENT_PENDING": ("payment_issue", "A pending-payment phrase supports the payment-issue intent."),
    "REFUND_PENDING": ("track_refund", "A pending-refund phrase supports tracking an existing refund."),
    "REFUND_REQUESTED": ("get_refund", "An explicit refund request supports the get-refund intent."),
    "ORDER_TRACKING": ("track_order", "An order-tracking phrase supports the track-order intent."),
    "CANCELLATION_REQUESTED": ("cancel_order", "An explicit cancellation phrase supports the cancel-order intent."),
    "DELIVERY_DELAY": ("delivery_period", "A delivery-delay phrase supports the delivery-period intent."),
    "ACCOUNT_ACCESS_ISSUE": ("recover_password", "An account sign-in phrase supports password recovery."),
}

PRIORITY_RULES = [
    PriorityRuleDefinition(
        rule_id="PRI-SECURITY-001",
        priority="P1",
        title="Possible account compromise",
        description="An active unauthorized-access signal requires urgent human verification.",
    ),
    PriorityRuleDefinition(
        rule_id="PRI-FINANCIAL-001",
        priority="P2",
        title="Payment or refund issue",
        description="An active duplicate-charge, pending-payment, or pending-refund signal needs prompt review.",
    ),
    PriorityRuleDefinition(
        rule_id="PRI-FULFILMENT-001",
        priority="P2",
        title="Delivery or account-access friction",
        description="An active delivery-delay or account-access signal needs prompt support attention.",
    ),
    PriorityRuleDefinition(
        rule_id="PRI-INFORMATIONAL-001",
        priority="P4",
        title="Low-impact information request",
        description="A configured informational or newsletter intent receives the low default priority.",
    ),
    PriorityRuleDefinition(
        rule_id="PRI-DEFAULT-001",
        priority="P3",
        title="Routine support request",
        description="Requests without a higher-priority policy trigger receive the routine default.",
    ),
]

P4_INTENTS = {
    "check_payment_methods",
    "check_refund_policy",
    "delivery_options",
    "newsletter_subscription",
}

NEGATION_BEFORE_SIGNAL = re.compile(
    r"\b(?:not|never|no|don't|do not|didn't|did not|won't|will not|can't|cannot|isn't|is not|wasn't|was not)"
    r"(?:\s+[\w'-]+){0,3}\s*$",
    re.IGNORECASE,
)
RESOLUTION_AFTER_SIGNAL = re.compile(
    r"\b(?:already\s+(?:resolved|fixed|reversed|refunded)|"
    r"(?:the\s+)?(?:issue|problem|case|charge|payment|refund|delivery|package|order|account)\s+"
    r"(?:is|was|has been)\s+(?:resolved|fixed|reversed|refunded|received|delivered|secured)|"
    r"charge\s+(?:was|has been)\s+reversed|refund\s+(?:was|has been)\s+received|"
    r"package\s+(?:has\s+)?arrived|order\s+(?:has\s+)?arrived|account\s+(?:is|has been)\s+secured)\b",
    re.IGNORECASE,
)


def get_decision_policy() -> dict[str, Any]:
    """Return the complete, versioned policy contract without loading models."""
    return {
        "policy_version": POLICY_VERSION,
        "taxonomy_version": TAXONOMY_VERSION,
        "issue_categories": sorted(CATEGORY_DESCRIPTIONS),
        "category_descriptions": dict(CATEGORY_DESCRIPTIONS),
        "intent_to_category": dict(sorted(INTENT_TO_CATEGORY.items())),
        "priority_rules": [item.model_dump() for item in PRIORITY_RULES],
        "needs_review_rules": [
            "MODEL_DISAGREEMENT",
            "NO_UNAMBIGUOUS_SELECTED_INTENT",
            "LOW_UNCALIBRATED_RANKING_MARGIN",
            "SIGNAL_TARGET_NOT_IN_MODEL_TOP_K",
            "MULTIPLE_REFINEMENT_TARGETS",
            "UNMAPPED_INTENT",
            "HIGH_RISK_SECURITY_SIGNAL_REQUIRES_HUMAN_REVIEW",
        ],
        "note": (
            "Categories and priority rules are manually authored SupportIQ policy v1, not ground-truth labels learned "
            "from the classifier. Model scores are uncalibrated ranking probabilities. No automatic customer action is taken."
        ),
    }


def _assess_signals(text: str, raw_signals: list[dict[str, Any]]) -> list[DecisionSignalAssessment]:
    assessments: list[DecisionSignalAssessment] = []
    for signal in raw_signals:
        start, end = signal["start"], signal["end"]
        preceding = text[max(0, start - 60) : start]
        following = text[end : min(len(text), end + 120)].split("\n", 1)[0]
        if NEGATION_BEFORE_SIGNAL.search(preceding):
            status, reason = "negated", "A bounded negation cue appears immediately before the matched phrase."
        elif RESOLUTION_AFTER_SIGNAL.search(following):
            status, reason = "resolved", "A configured resolution cue appears shortly after the matched phrase."
        else:
            status, reason = "active", "A configured lexical signal was found without a nearby negation or resolution cue."
        assessments.append(
            DecisionSignalAssessment(
                signal_code=signal["signal_code"],
                matched_text=signal["matched_text"],
                start=start,
                end=end,
                status=status,
                status_reason=reason,
            )
        )
    return assessments


def _ranking_margin(prediction: dict[str, Any]) -> float | None:
    top_k = prediction.get("top_k") or []
    if len(top_k) < 2:
        return None
    first, second = top_k[0].get("score"), top_k[1].get("score")
    if first is None or second is None:
        return None
    return round(max(0.0, min(1.0, float(first) - float(second))), 8)


def _select_base_intent(
    payload: DecisionRequest,
    model_results: dict[str, dict[str, Any]],
) -> tuple[str | None, str | None, str, bool]:
    """Return selected model, base intent, agreement state, and disagreement flag."""
    if payload.model != "both":
        model_id = payload.model
        return model_id, str(model_results[model_id]["intent"]), "single_model", False

    tfidf_intent = str(model_results["tfidf"]["intent"])
    distilbert_intent = str(model_results["distilbert"]["intent"])
    disagrees = tfidf_intent != distilbert_intent
    agreement = "disagreement" if disagrees else "agreement"

    if payload.decision_model:
        return payload.decision_model, str(model_results[payload.decision_model]["intent"]), agreement, disagrees
    if not disagrees:
        return "consensus", tfidf_intent, agreement, False
    return None, None, agreement, True


def _refine_intent(
    base_intent: str | None,
    selected_model: str | None,
    model_results: dict[str, dict[str, Any]],
    signals: list[DecisionSignalAssessment],
) -> tuple[str | None, str | None, str, list[str]]:
    if base_intent is None or selected_model is None:
        return None, None, "No unambiguous base intent was available for refinement.", []

    if selected_model == "consensus":
        candidate_intents = {
            str(item["intent"])
            for result in model_results.values()
            for item in (result.get("top_k") or [])
        }
    else:
        candidate_intents = {
            str(item["intent"])
            for item in (model_results[selected_model].get("top_k") or [])
        }
        candidate_intents.add(base_intent)

    supported_targets: dict[str, tuple[str, str]] = {}
    review_reasons: list[str] = []
    for signal in signals:
        if signal.status != "active" or signal.signal_code not in REFINEMENT_TARGETS:
            continue
        target, explanation = REFINEMENT_TARGETS[signal.signal_code]
        if target in candidate_intents:
            supported_targets[target] = (signal.signal_code, explanation)
        elif target != base_intent:
            review_reasons.append("SIGNAL_TARGET_NOT_IN_MODEL_TOP_K")

    if len(supported_targets) > 1:
        return base_intent, None, "Multiple active signals support different intent refinements; the base intent was retained.", [*review_reasons, "MULTIPLE_REFINEMENT_TARGETS"]
    if not supported_targets:
        return base_intent, None, "The classifier intent was retained; no supported refinement rule changed it.", review_reasons

    target, (signal_code, explanation) = next(iter(supported_targets.items()))
    if target == base_intent:
        return base_intent, None, f"The active {signal_code} evidence agrees with the classifier intent. {explanation}", review_reasons
    return target, f"REFINE-{signal_code}-001", f"Intent refined from '{base_intent}' to '{target}'. {explanation}", review_reasons


def _choose_priority(
    final_intent: str | None,
    signals: list[DecisionSignalAssessment],
) -> tuple[str, str, str, list[DecisionSignalAssessment]]:
    active_codes = {item.signal_code for item in signals if item.status == "active"}
    active_evidence = [item for item in signals if item.status == "active"]

    if "UNAUTHORIZED_ACCESS" in active_codes:
        evidence = [item for item in active_evidence if item.signal_code == "UNAUTHORIZED_ACCESS"]
        return (
            "P1",
            "PRI-SECURITY-001",
            "Possible unauthorized account access was detected. Urgent human verification is required; this is not a confirmed compromise.",
            evidence,
        )

    financial = active_codes.intersection({"DUPLICATE_CHARGE", "PAYMENT_PENDING", "REFUND_PENDING"})
    if financial:
        evidence = [item for item in active_evidence if item.signal_code in financial]
        return (
            "P2",
            "PRI-FINANCIAL-001",
            "Active payment or refund evidence was detected and warrants prompt support attention.",
            evidence,
        )

    fulfilment = active_codes.intersection({"DELIVERY_DELAY", "ACCOUNT_ACCESS_ISSUE"})
    if fulfilment:
        evidence = [item for item in active_evidence if item.signal_code in fulfilment]
        return (
            "P2",
            "PRI-FULFILMENT-001",
            "An active delivery-delay or account-access signal warrants prompt support attention.",
            evidence,
        )

    if final_intent in P4_INTENTS:
        return (
            "P4",
            "PRI-INFORMATIONAL-001",
            "The refined intent is in the configured low-impact informational group; no elevated active signal was found.",
            [],
        )

    return (
        "P3",
        "PRI-DEFAULT-001",
        "No configured higher-priority signal was active; the routine support default was applied.",
        [],
    )


def make_business_decision(payload: DecisionRequest, request_id: str) -> BusinessDecisionResponse:
    """Run both evidence extraction and the explainable business policy pipeline."""
    registry = get_model_registry()
    try:
        model_results = registry.predict_many(payload.text, payload.model, top_k=5)
    except ModelUnavailableError as exc:
        raise SupportIQAPIError(
            status_code=503,
            code="MODEL_NOT_AVAILABLE",
            message="One or more requested model artifacts are not available for decision analysis.",
            details={"unavailable_models": exc.unavailable_models, "error_codes": exc.error_codes},
        ) from exc
    except ModelInferenceError as exc:
        raise SupportIQAPIError(
            status_code=503,
            code="MODEL_INFERENCE_FAILED",
            message="The requested model could not complete decision analysis.",
            details={"model_id": exc.model_id},
        ) from exc

    extraction_raw = extract_information(payload.text)
    signals = _assess_signals(payload.text, extraction_raw["signals"])
    selected_model, base_intent, agreement, model_disagreement = _select_base_intent(payload, model_results)
    refined_intent, refinement_rule_id, refinement_explanation, refinement_review_reasons = _refine_intent(
        base_intent, selected_model, model_results, signals
    )
    final_intent = refined_intent or base_intent
    category = INTENT_TO_CATEGORY.get(final_intent) if final_intent else None

    if selected_model == "consensus":
        margins = [value for value in (_ranking_margin(model_results[key]) for key in model_results) if value is not None]
        margin = min(margins) if margins else None
        margin_semantics = "Minimum uncalibrated top-1 minus top-2 ranking margin across agreeing models; heuristic only."
    elif selected_model:
        margin = _ranking_margin(model_results[selected_model])
        margin_semantics = "Uncalibrated top-1 minus top-2 model score; a ranking heuristic, not calibrated confidence."
    else:
        margin = None
        margin_semantics = "Unavailable because no single decision model was selected."

    priority, priority_rule_id, priority_explanation, priority_evidence = _choose_priority(final_intent, signals)

    review_reasons: list[str] = []
    if model_disagreement:
        review_reasons.append("MODEL_DISAGREEMENT")
    if final_intent is None:
        review_reasons.append("NO_UNAMBIGUOUS_SELECTED_INTENT")
    if margin is not None and margin < RANKING_MARGIN_REVIEW_THRESHOLD:
        review_reasons.append("LOW_UNCALIBRATED_RANKING_MARGIN")
    review_reasons.extend(refinement_review_reasons)
    if final_intent is not None and category is None:
        review_reasons.append("UNMAPPED_INTENT")
    if priority == "P1":
        review_reasons.append("HIGH_RISK_SECURITY_SIGNAL_REQUIRES_HUMAN_REVIEW")
    # Preserve stable order while removing duplicate review codes.
    review_reasons = list(dict.fromkeys(review_reasons))
    needs_review = bool(review_reasons)

    reasons: list[DecisionReason] = []
    if base_intent is not None:
        reasons.append(DecisionReason(code="BASE_INTENT_SELECTED", message=f"Base intent selected as '{base_intent}'."))
    else:
        reasons.append(DecisionReason(code="BASE_INTENT_UNRESOLVED", message="The two requested classifiers disagreed and no decision_model was explicitly selected."))
    if refinement_rule_id:
        reasons.append(DecisionReason(code="INTENT_REFINED_BY_SIGNAL", message=refinement_explanation))
    reasons.append(DecisionReason(code=priority_rule_id, message=priority_explanation))
    for code in review_reasons:
        reasons.append(DecisionReason(code=code, message=code.replace("_", " ").capitalize() + "."))

    decision_status = "unresolved" if final_intent is None else "needs_review" if needs_review else "classified"
    if model_disagreement and payload.decision_model:
        selected_note = f"The caller explicitly selected {payload.decision_model} as the decision model; model disagreement still requires review."
    elif selected_model == "consensus":
        selected_note = "Both classifiers agreed on the base intent; consensus was used for this request only."
    elif selected_model:
        selected_note = f"The caller selected {selected_model}; this does not designate a production winner."
    else:
        selected_note = "No decision model could be selected from disagreeing model outputs."

    return BusinessDecisionResponse(
        request_id=request_id,
        policy_version=POLICY_VERSION,
        taxonomy_version=TAXONOMY_VERSION,
        model_results={key: ModelPrediction(**value) for key, value in model_results.items()},
        model_agreement=agreement,
        selected_model=selected_model,
        base_intent=base_intent,
        refined_intent=refined_intent,
        final_intent=final_intent,
        issue_category=category,
        refinement_rule_id=refinement_rule_id,
        refinement_explanation=refinement_explanation,
        signal_assessments=signals,
        extraction=DecisionExtractionEvidence(
            business_objects=extraction_raw["business_objects"],
            slots=extraction_raw["slots"],
            signals=extraction_raw["signals"],
            counts=ExtractionCounts(**extraction_raw["counts"]),
        ),
        ranking_margin=margin,
        ranking_margin_semantics=margin_semantics,
        priority=priority,
        priority_rule_id=priority_rule_id,
        priority_explanation=priority_explanation,
        priority_evidence=priority_evidence,
        decision_reasons=reasons,
        needs_review=needs_review,
        needs_review_reasons=review_reasons,
        decision_status=decision_status,
        note=(
            f"{selected_note} Category and priority results are policy v1. "
            "Scores are uncalibrated; active-signal status uses bounded lexical negation/resolution cues. "
            "No ticket, account, payment, or customer action is executed."
        ),
    )
