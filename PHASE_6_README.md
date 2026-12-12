# SupportIQ — Phase 6

## Frontend-to-Backend Integration

### Objective

Connect the Next.js Workbench to the versioned FastAPI API using a typed client and truthful service/model availability states.

### Implemented scope

- Typed API client in `frontend/lib/supportiq-api.ts`.
- Live readiness and model availability checks.
- Real `POST /api/v1/analyze` request.
- Loading state on submission.
- Structured handling for API errors and request IDs.
- Clear network failure state.
- Updated privacy and planned-output messaging.
- Updated root README milestone.

### Local API configuration

The API client defaults to:

`http://127.0.0.1:8000`

Optional frontend configuration in `frontend/.env.local`:

`NEXT_PUBLIC_SUPPORTIQ_API_URL=http://127.0.0.1:8000`

Restart the Next.js development server after changing this value.

### Expected current behavior

- API health check succeeds and the Workbench shows `API CONNECTED`.
- Model metadata reports no registered inference models.
- The model status shows `MODELS NOT REGISTERED`.
- Submitting a valid message sends a real POST request.
- The backend returns HTTP 503 with `ANALYSIS_PIPELINE_UNAVAILABLE`.
- The Workbench displays the server error code and request ID.
- No prediction, confidence score or priority is fabricated.

### Verification

Frontend:

```powershell
cd frontend
pnpm lint
pnpm exec tsc --noEmit
pnpm build
```

Backend, from the repository root:

```powershell
$python = ".\.venv\Scripts\python.exe"
Set-Location .\backend
& $python -m pytest -q
```

### Out of scope

- Model training or registration.
- A successful prediction response schema.
- Entity extraction and priority rules.
- Persisted ticket history.
- Authentication or database.
- Production deployment.

### Definition of done

- Workbench reports real API connectivity.
- Model availability is driven by `/api/v1/model-info`.
- Submit invokes the real analysis endpoint.
- 503, 422 and network failure states are distinguishable.
- Request ID is shown when supplied by the API.
- Frontend lint, typecheck and production build pass.
- Backend regression tests pass.
- Manual browser verification passes.
- Git checkpoint is pushed.
