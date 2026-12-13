# SupportIQ — Official Phase 11: Information Extraction

## Goal

Deliver a deterministic, explainable extraction engine for customer-support messages. Phase 11 identifies business-object mentions, labelled structured slots, and textual support signals. It does not perform intent classification, intent refinement, category assignment, priority assignment, sentiment analysis, or business actions.

## Architecture

- Pure extraction logic: `backend/app/services/extraction_service.py`
- Pydantic request/response schemas: `backend/app/schemas/extraction.py`
- FastAPI route: `backend/app/api/routes/extraction.py`
- Route registration: `backend/app/api/router.py`
- Tests: `backend/tests/test_phase11_extraction.py`

The existing `/api/v1/analyze` inference contract is preserved. Phase 11 adds the separate `POST /api/v1/extract` endpoint.

## Extracted information

### Business objects

The controlled vocabulary includes payment, transaction, refund, order, invoice, payment card (credit/debit card), bank account, shipping address, and delivery/shipment/package/parcel. Aliases are mapped to canonical object values. Each match includes its exact source text and span.

### Structured slots

- Labelled transaction/payment/txn IDs.
- Labelled order IDs.
- Labelled invoice IDs.
- Currency amounts with INR, USD, EUR, and GBP symbols/codes/known word forms.
- Explicit dates with four-digit years: ISO `YYYY-MM-DD`, day-first numeric dates, and English month names.

Identifier values are extracted only when introduced by an explicit label. Long digit-only values between 13 and 19 digits are skipped as a conservative privacy guard. The extractor does not extract payment-card or bank-account numbers.

### Textual signals

Current lexical signal codes include `DUPLICATE_CHARGE`, `PAYMENT_PENDING`, `REFUND_PENDING`, `REFUND_REQUESTED`, `DELIVERY_DELAY`, `ORDER_TRACKING`, `ACCOUNT_ACCESS_ISSUE`, `UNAUTHORIZED_ACCESS`, and `CANCELLATION_REQUESTED`.

A signal is evidence that a configured phrase/pattern appeared. It is not a conclusion about polarity, truth, urgency, severity, or policy. Negation/resolution reasoning and priority rules belong to official Phase 12.

## API contract

`POST /api/v1/extract`

Request:

```json
{
  "text": "Order ID: ORD-7788. I was charged twice and my refund is pending."
}
```

Response includes `request_id`, `extractor_version`, `result_scope`, `offset_unit`, `business_objects`, `slots`, `signals`, `counts`, `warnings`, and `status`.

Offsets are zero-based Python Unicode-codepoint positions against the exact original input. The request text is not stripped or normalized before matching. Input is limited to 1–5,000 characters. Unknown request properties are rejected. The existing common FastAPI validation-error envelope and request-ID middleware are reused.

## Design constraints and limitations

- Rule-based only; no spaCy dependency and no custom NER model is trained in this phase.
- The controlled vocabulary and regex patterns are an initial version and need domain review against a representative labelled extraction dataset.
- Textual signals are not polarity-aware and may also match negated or already-resolved statements.
- Numeric dates are interpreted as DD/MM/YYYY for this India-based project; dates without a four-digit year are not extracted.
- Only currency-tagged amounts are extracted. Unlabelled bare numbers are not treated as amounts or IDs.
- This phase does not change `/api/v1/analyze`; full pipeline orchestration belongs to later official phases.
- Customer text is not logged or persisted by this extractor.

## Validation

Run the full backend test suite from `backend/`:

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Run the ML regression suite from the repository root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s ml\tests -p "test_*.py" -v
```

Live API smoke request:

```powershell
$body = @{ text = "Order ID: ORD-7788. I was charged twice and my refund is pending." } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/extract" -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 10
```

## Completion criteria

- Extraction module, request/response schemas, and API route are registered.
- Business objects, labelled IDs, currency amounts, explicit dates, and configured textual signals are covered by tests.
- Span tests prove every returned offset selects the exact original substring.
- Validation errors preserve the existing API error envelope and do not echo rejected customer text.
- Existing inference endpoints and Phase 8–10 ML tests remain passing.
