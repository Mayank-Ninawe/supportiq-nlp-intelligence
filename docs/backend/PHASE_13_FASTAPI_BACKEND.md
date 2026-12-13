\
# SupportIQ — Official Phase 13: FastAPI Backend Development

## Goal

Consolidate the backend into a typed, observable FastAPI service that exposes the local model providers, Phase 11 extraction engine, and Phase 12 business-intelligence decision pipeline through stable versioned API contracts.

## What Phase 13 completes

The preceding implementation phases introduced model inference (`/api/v1/analyze`), information extraction (`/api/v1/extract`), and business decisions (`/api/v1/decide`). Phase 13 hardens and documents the backend contract rather than duplicating those services.

- Adds `GET /api/v1/capabilities`, a read-only inventory of inference providers, extraction and business-intelligence modules, version identifiers, and API endpoints.
- Adds explicit OpenAPI tag descriptions for the backend modules.
- Adds server-generated `X-Request-ID` and `X-Process-Time-Ms` headers to responses.
- Adds `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, and `Cache-Control: no-store` response headers.
- Exposes operational headers to the configured browser origins through CORS.
- Preserves the common structured error envelope and ensures validation failures do not echo submitted customer text.
- Updates older pytest-style backend tests to the current Phase 11/12 API contract.
- Adds full backend contract tests and a real-local-model ASGI smoke test.

## API inventory

| Method | Endpoint | Responsibility |
|---|---|---|
| GET | `/` | Service root |
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | API readiness and inference capability summary |
| GET | `/api/v1/health` | Local model runtime status |
| GET | `/api/v1/model-info` | Model provider status, version fingerprint and device |
| POST | `/api/v1/analyze` | Base intent classification |
| POST | `/api/v1/extract` | Business objects, structured slots and lexical signals |
| POST | `/api/v1/decide` | Full intent/extraction/category/priority/review orchestration |
| GET | `/api/v1/decision-policy` | Versioned business taxonomy and policy |
| GET | `/api/v1/taxonomy` | Intent and category taxonomy |
| GET | `/api/v1/metrics` | Published Phase 10 evaluation evidence |
| GET | `/api/v1/examples` | Curated examples publication status |
| GET | `/api/v1/capabilities` | Runtime backend module and endpoint inventory |
| GET | `/openapi.json` | Machine-readable OpenAPI contract |

## Operational headers

- `X-Request-ID`: server-generated UUID hex for request correlation. Caller-provided values are not trusted.
- `X-Process-Time-Ms`: request processing duration in milliseconds, measured within the ASGI application.
- `X-Content-Type-Options: nosniff`.
- `Referrer-Policy: no-referrer`.
- `Cache-Control: no-store`, because request/response payloads may contain customer information.

The duration header is application processing time, not end-to-end network latency or a load-test benchmark.

## Capability semantics

`service_status=ready` means the API process and metadata endpoints are available. `inference_status` separately reports `ready`, `degraded`, or `unavailable` based on the actual local model providers. Rule-based extraction and the versioned business policy are reported as active local modules. No production model winner is selected.

## Error contract

Errors use `{ "error": { "code", "message", "request_id", "details" } }`. Validation failures use HTTP 422; missing model artifacts or inference failures use structured HTTP 503 errors; unknown routes use a structured HTTP 404 error. Submitted customer text is not echoed in validation errors. The application logs an exception type and request ID for unexpected errors, not the request body.

## Model loading and orchestration

- Model artifacts remain local-only; no runtime downloads are introduced.
- The existing thread-safe, lazy model registry remains the source of provider status and predictions.
- `both` inference remains atomic: no partial prediction response if one provider is unavailable.
- `/api/v1/decide` composes the model registry, Phase 11 extraction, and Phase 12 deterministic policy.
- The `decision_model` parameter is request-scoped; it does not select a permanent/production winner.
- Scores remain uncalibrated ranking probabilities. Business policy categories and priority rules are manually authored v1 rules requiring domain-owner validation.
- No ticket, account, payment, or customer action is executed.

## Validation

Run from `backend/` with the repository virtual environment:

```powershell
..\.venv\Scripts\python.exe -m pytest -q tests
```

Run ML regression tests from repository root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s ml\tests -p "test_*.py" -v
```

Run the real local model/backend smoke test from `backend/`:

```powershell
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe scripts\phase13_backend_smoke.py
```

Start the local API:

```powershell
Set-Location "D:\supportiq-nlp-intelligence\backend"
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` to inspect the OpenAPI UI. Keep one Uvicorn worker for the local GPU setup; multiple workers create separate model copies and multiply RAM/VRAM use.

## Out of scope

- Next.js browser integration and UI acceptance belong to official Phase 14.
- Vercel/Render/Hugging Face deployment belongs to official Phase 15.
- Authentication, database persistence, ticket creation, customer communications, and automatic payment/account actions are not added here.
- Production policy sign-off, model calibration, and production-traffic validation remain separate work.
