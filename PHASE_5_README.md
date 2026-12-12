# SupportIQ — Phase 5 Implementation Pack

## Phase

**Phase 5: Backend API Foundation and Typed Analysis Contract**

## Goal

Create a versioned FastAPI surface that the Workbench can connect to in a later phase. Establish request validation, stable error responses, capability-aware health checks and metadata endpoints.

## Scope in this phase

- Preserve the existing root endpoint and `/health/live`.
- Add `/health/ready`.
- Add versioned `/api/v1` routes:
  - `GET /taxonomy`
  - `GET /examples`
  - `GET /model-info`
  - `GET /metrics`
  - `POST /analyze`
- Add Pydantic v2 request/response schemas.
- Add consistent error envelopes and request IDs.
- Make CORS origins configurable through `SUPPORTIQ_CORS_ORIGINS`.
- Add backend tests for validation, errors, metadata and CORS.
- Do not connect the frontend yet.
- Do not train models, fabricate predictions, or invent dataset labels/metrics.

## Verified compatibility baseline

This pack is designed around the repository's existing structure:
- `backend/app/main.py`
- `backend/tests/test_health.py`
- FastAPI and Pydantic are already present in `backend/requirements.txt`.
- The frontend uses the model values `tfidf`, `distilbert`, `both`.
- The Workbench accepts a 12-character minimum and 5,000-character maximum.
- Run the API from the `backend` directory using `app.main:app`.

No new Python dependency is required by this pack.

## Files in this pack

### New files

- `backend/app/api/__init__.py`
- `backend/app/api/router.py`
- `backend/app/api/routes/__init__.py`
- `backend/app/api/routes/health.py`
- `backend/app/api/routes/system.py`
- `backend/app/api/routes/analysis.py`
- `backend/app/schemas/__init__.py`
- `backend/app/schemas/analysis.py`
- `backend/app/schemas/errors.py`
- `backend/app/schemas/system.py`
- `backend/app/core/__init__.py`
- `backend/app/core/errors.py`
- `backend/app/core/settings.py`
- `backend/app/services/__init__.py`
- `backend/app/services/analysis_service.py`
- `backend/tests/test_api_v1.py`
- `docs/api/API_CONTRACT.md`
- `PHASE_5_README.md`

### Updated files

- `backend/app/main.py`
- `backend/tests/test_health.py`

`backend/requirements.txt`, frontend files, ML folders, model artifacts and dataset files are not modified.

## Apply safely — Windows PowerShell

First ensure the repository is clean or commit/stash any unrelated work.

```powershell
$root = "D:\supportiq-nlp-intelligence"
$zip = "$HOME\Downloads\SupportIQ_Phase_5_Backend_API_Foundation.zip"
$backup = Join-Path $env:TEMP "SupportIQ-Phase5-Backup"

New-Item -ItemType Directory -Force $backup | Out-Null

Copy-Item "$root\backend\app\main.py" "$backup\main.py" -Force
Copy-Item "$root\backend\tests\test_health.py" "$backup\test_health.py" -Force

if (-not (Test-Path $zip)) {
    throw "Phase 5 ZIP was not found at: $zip"
}

Expand-Archive -LiteralPath $zip -DestinationPath $root -Force
```

Review the changed files in VS Code before testing.

## Run backend tests

The repository's virtual environment is at the repository root. These commands use it explicitly and do not reinstall packages.

```powershell
$root = "D:\supportiq-nlp-intelligence"
$python = "$root\.venv\Scripts\python.exe"

Set-Location "$root\backend"
& $python -m pytest -q
```

Expected result: all Phase 1 health tests and Phase 5 API tests pass. The tests include a deliberate 503 response for valid analysis requests; that is expected while models are unavailable.

## Run the API

Open a separate PowerShell terminal:

```powershell
$root = "D:\supportiq-nlp-intelligence"
$python = "$root\.venv\Scripts\python.exe"

Set-Location "$root\backend"
& $python -m uvicorn app.main:app --reload
```

Open:
- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/health/live`
- `http://127.0.0.1:8000/health/ready`
- `http://127.0.0.1:8000/api/v1/taxonomy`
- `http://127.0.0.1:8000/api/v1/examples`
- `http://127.0.0.1:8000/api/v1/model-info`
- `http://127.0.0.1:8000/api/v1/metrics`

Use Swagger UI to submit a valid `POST /api/v1/analyze`. It should return HTTP 503 with `ANALYSIS_PIPELINE_UNAVAILABLE`. This is the correct outcome until real model artifacts are registered.

## Configuration

Default CORS origins:
- `http://localhost:3000`
- `http://127.0.0.1:3000`

To override them for a local session:

```powershell
$env:SUPPORTIQ_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"
```

Do not use `*` with credentialed CORS.

## Git checkpoint

Only after tests and manual endpoint checks pass:

```powershell
Set-Location "D:\supportiq-nlp-intelligence"

git status --short

git add backend/app/main.py backend/app/api backend/app/core backend/app/schemas backend/app/services backend/tests/test_health.py backend/tests/test_api_v1.py docs/api/API_CONTRACT.md PHASE_5_README.md

git commit -m "feat: establish versioned SupportIQ API foundation"

git push origin main
```

## Definition of Done

- Existing `/` and `/health/live` tests still pass.
- `/health/ready` distinguishes API readiness from analysis availability.
- All `/api/v1` metadata routes return typed, truthful states.
- Request validation enforces model enum, 12–5,000 characters and rejects unknown fields.
- Errors use the common `error` envelope and request ID.
- A valid analysis request returns intentional 503 until a real model is registered.
- Submitted customer text is not echoed in validation errors or logged by the analysis service.
- CORS allows the local Next.js origin.
- `pytest` passes.
- Swagger/OpenAPI lists the versioned endpoints.
- Git commit and push complete.

## Explicitly out of scope

- No frontend integration in this phase.
- No dataset download or label assumptions.
- No TF-IDF or DistilBERT training.
- No entity extraction or priority rules engine.
- No database, authentication, Docker or deployment setup.
- No mock or fabricated prediction payloads.

**Next phase boundary:** frontend-to-API integration should happen only after this API contract is tested and accepted.
