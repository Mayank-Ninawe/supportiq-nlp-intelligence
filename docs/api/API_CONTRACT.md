# SupportIQ API Contract — v1

## Base path

All application endpoints use `/api/v1`. System health endpoints remain outside that prefix.

## Current endpoints

| Method | Path | Purpose | Current state |
|---|---|---|---|
| GET | `/health/live` | Process liveness | Available |
| GET | `/health/ready` | API readiness and capability flags | Available |
| GET | `/api/v1/taxonomy` | Intent labels, issue categories and priority levels | Intent/category labels pending dataset audit |
| GET | `/api/v1/examples` | Curated API examples | Pending |
| GET | `/api/v1/model-info` | Registered model availability | No models trained/registered |
| GET | `/api/v1/metrics` | Evaluation results | Not evaluated |
| POST | `/api/v1/analyze` | Validate and request support-ticket analysis | Returns typed 503 until a model is registered |

## Analysis request

```json
{
  "text": "I was charged twice for my order and one payment is still pending.",
  "model": "both",
  "decision_model": "tfidf"
}
```

- `text`: trimmed customer message, 12–5,000 characters.
- `model`: `tfidf`, `distilbert` or `both`; defaults to `both`.
- `decision_model`: optional `tfidf` or `distilbert`; only valid when `model` is `both`. It identifies which base prediction should drive later downstream refinement. No voting/averaging is implied.

## Error response

Errors use one stable envelope:

```json
{
  "error": {
    "code": "ANALYSIS_PIPELINE_UNAVAILABLE",
    "message": "The analysis pipeline is not available yet.",
    "request_id": "server-generated-request-id",
    "details": {
      "analysis_status": "not_configured"
    }
  }
}
```

- `422`: request schema validation failed (`VALIDATION_ERROR`).
- `503`: request is valid, but no trained/registered analysis model is available (`ANALYSIS_PIPELINE_UNAVAILABLE`).
- `X-Request-ID` is returned on responses. Submitted customer text is not copied into validation errors or logged by the analysis service.

## Honest availability states

The taxonomy and examples endpoints intentionally return empty lists with explicit pending states until the source dataset has been inspected and curated. Model-info and metrics likewise report unavailable/not-evaluated states. These endpoints do not invent intent labels, metrics or predictions.

The readiness endpoint reports the API process as ready for metadata/validation traffic while explicitly marking analysis unavailable. This distinction avoids treating a running API as proof that ML inference is ready.
