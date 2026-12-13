# SupportIQ — Official Phase 12: Business Intelligence Engine

## Goal

Combine Phase 9/10 intent-classifier evidence with Phase 11 extraction evidence to produce an explainable, versioned business-policy result:

- request-scoped intent selection and conservative intent refinement;
- an explicit 27-intent to 11-category SupportIQ mapping;
- deterministic P1–P4 priority policy;
- decision reasons and source-signal evidence;
- a `needs_review` policy for ambiguous, conflicting, unmapped, or high-risk cases.

The engine does not create tickets, contact customers, change accounts, reverse payments, or execute other business actions.

## Architecture

- Policy contracts: `backend/app/schemas/decision.py`
- Pure policy and orchestration service: `backend/app/services/decision_service.py`
- FastAPI routes: `backend/app/api/routes/decision.py`
- Route registration: `backend/app/api/router.py`
- Taxonomy endpoint update: `backend/app/api/routes/system.py` and `backend/app/schemas/system.py`
- Tests: `backend/tests/test_phase12_decision.py`
- Real local model smoke script: `backend/scripts/phase12_decision_smoke.py`

## API

### `POST /api/v1/decide`

Request:

```json
{
  "text": "I was charged twice for order ORD-7788 and my refund is still pending.",
  "model": "both"
}
```

`model` accepts `tfidf`, `distilbert`, or `both`. When `both` predicts different intents, the decision remains unresolved and `needs_review=true` unless the caller explicitly supplies `decision_model` (`tfidf` or `distilbert`). An explicit choice is request-scoped and does not designate a production winner; disagreement still requires review. When both models agree, the common intent is used for that request only.

The endpoint returns model results, model agreement, selected/base/refined/final intent, issue category, refinement rule, Phase 11 extraction evidence, signal assessments, priority and triggering rule, explanations, ranking-margin metadata, decision reasons, and review reasons.

### `GET /api/v1/decision-policy`

Returns the active policy/taxonomy versions, category descriptions, 27-intent mapping, priority rules, and review conditions.

### `GET /api/v1/taxonomy`

Now publishes the 11 SupportIQ issue categories and `priority_policy_status=implemented_v1`, alongside the model's intent labels. The note explicitly states that categories come from the manually authored SupportIQ business taxonomy and are not model-learned source labels.

Existing `/api/v1/analyze` and `/api/v1/extract` contracts remain registered and unchanged.

## Intent-to-category mapping

The SupportIQ taxonomy v1 contains 11 categories:

| Category | Included intents |
|---|---|
| `ACCOUNT_MANAGEMENT` | `create_account`, `delete_account`, `edit_account`, `switch_account` |
| `ACCOUNT_ACCESS` | `recover_password`, `registration_problems` |
| `ORDER_MANAGEMENT` | `place_order`, `change_order` |
| `ORDER_CANCELLATION` | `cancel_order`, `check_cancellation_fee` |
| `ORDER_TRACKING` | `track_order` |
| `DELIVERY_AND_ADDRESS` | `delivery_options`, `delivery_period`, `change_shipping_address`, `set_up_shipping_address` |
| `PAYMENT` | `check_payment_methods`, `payment_issue` |
| `REFUND` | `check_refund_policy`, `get_refund`, `track_refund` |
| `INVOICE` | `check_invoice`, `get_invoice` |
| `CUSTOMER_RELATIONS` | `complaint`, `contact_customer_service`, `contact_human_agent`, `review` |
| `NEWSLETTER` | `newsletter_subscription` |

This mapping is hand-authored for SupportIQ's business workflow. Phase 7's supervised model pipeline uses `instruction` and `intent`; it does not train a category classifier or validate this mapping as a ground-truth category label. The mapping therefore needs independent product/domain-owner validation before production use.

Unknown intent labels are not silently mapped. They return `issue_category=null` and add `UNMAPPED_INTENT` to review reasons.

## Intent refinement

Refinement is deliberately narrow and deterministic. A configured active Phase 11 signal can suggest a target intent only if that target appears in the selected model's returned top-k candidate list (or in the union of both candidate lists for request-scoped consensus).

Current mappings:

| Active signal | Candidate refinement |
|---|---|
| `DUPLICATE_CHARGE` | `payment_issue` |
| `PAYMENT_PENDING` | `payment_issue` |
| `REFUND_PENDING` | `track_refund` |
| `REFUND_REQUESTED` | `get_refund` |
| `ORDER_TRACKING` | `track_order` |
| `CANCELLATION_REQUESTED` | `cancel_order` |
| `DELIVERY_DELAY` | `delivery_period` |
| `ACCOUNT_ACCESS_ISSUE` | `recover_password` |

If a signal's target is absent from top-k, the base intent is retained and `SIGNAL_TARGET_NOT_IN_MODEL_TOP_K` is raised. If active signals support multiple different target intents, the base intent is retained and `MULTIPLE_REFINEMENT_TARGETS` is raised. Refinement never changes the underlying model output; both base and final intents are returned.

## Signal status, polarity, and resolution

Phase 11 signals are lexical evidence, not semantic conclusions. Phase 12 adds bounded context checks:

- a configured negation phrase immediately before a signal marks it `negated`;
- a configured resolution phrase shortly after a signal marks it `resolved`;
- otherwise the signal is `active`.

This is a deliberately limited rule-based heuristic, not full natural-language understanding. Negation scope, coreference, sarcasm, mixed clauses, and complex resolution statements may be missed. The response exposes the status and reason so a consumer can audit the rule. Any ambiguous or high-risk case should be reviewed by a human.

## Priority policy v1

No numeric priority score is generated. The engine selects the highest applicable rule:

| Priority | Rule ID | Trigger |
|---|---|---|
| `P1` | `PRI-SECURITY-001` | Active `UNAUTHORIZED_ACCESS`; requires human verification and `needs_review=true`. It is a possible security event, not a confirmed account compromise. |
| `P2` | `PRI-FINANCIAL-001` | Active `DUPLICATE_CHARGE`, `PAYMENT_PENDING`, or `REFUND_PENDING`. |
| `P2` | `PRI-FULFILMENT-001` | Active `DELIVERY_DELAY` or `ACCOUNT_ACCESS_ISSUE`. |
| `P4` | `PRI-INFORMATIONAL-001` | `check_payment_methods`, `check_refund_policy`, `delivery_options`, or `newsletter_subscription` with no higher-priority active signal. |
| `P3` | `PRI-DEFAULT-001` | Routine fallback if no stronger configured rule applies. |

Only signals classified as `active` can trigger signal-based priority. `negated` and `resolved` signals remain in the response for audit but do not trigger P1/P2 rules. This is an initial operational policy, not a validated SLA or legal/regulatory severity rubric. A business owner must review the priority definitions before production routing.

## `needs_review` policy

The engine sets `needs_review=true` for:

- `MODEL_DISAGREEMENT` (including when an explicit decision model is chosen);
- no unambiguous selected intent;
- a top-1 minus top-2 score margin below `0.05`;
- signal-supported refinement target missing from top-k;
- multiple active signals supporting different refinement targets;
- an intent with no category mapping;
- any active P1 security signal.

The ranking margin is calculated from raw, uncalibrated model outputs. It is a routing heuristic only—not calibrated confidence, probability of correctness, or an automatic rejection threshold. No confidence calibration has been evaluated.

## Validation and provenance limits

- Category mapping is a manually authored SupportIQ taxonomy v1, not a supervised category model.
- Priority rules are deterministic policy rules and have not been validated against production ticket outcomes or contractual SLAs.
- Phase 10 test metrics are from the Bitext synthetic/hybrid held-out set, not representative production traffic.
- Phase 10 near-duplicate review was partial and assistant-assisted, not independent domain-expert validation.
- Signal negation/resolution checks are bounded lexical heuristics.
- The endpoint does not execute business actions or persist/log submitted customer text.
- No production classifier winner is selected. Model choice is explicit per request or request-scoped consensus only.

## Phase 11 regression compatibility

The Phase 11 API regression suite originally asserted that `/api/v1/taxonomy` returned `priority_policy_status=not_implemented` and an empty category list. That was correct before Phase 12. Phase 12 intentionally publishes the manually authored policy v1 taxonomy, so the existing regression test is migrated to assert `implemented_v1`, all 11 category names, and the reserved P1-P4 levels while retaining its runtime-backed intent-label assertion. The installer backs up this existing test file and includes it in rollback and the explicit Git staging allowlist.

## Validation commands

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p "test_*.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s ml\tests -p "test_*.py" -v
```

The installer additionally runs a real local-artifact orchestration smoke test using both existing models.

## Completion criteria

- Versioned 27-intent to 11-category mapping is published and unknown labels are flagged.
- Intent refinement is evidence-backed and limited to model top-k candidates.
- Priority rules P1–P4 return rule IDs, explanations, and source evidence.
- Negated/resolved signal cues are surfaced and do not trigger priority rules.
- Model disagreement, ranking ambiguity, unmapped intents, refinement conflicts, and active security cases trigger review as documented.
- Existing inference/extraction APIs and Phase 8–11 regressions remain passing.
