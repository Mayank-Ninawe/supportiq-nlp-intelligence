# SupportIQ — Phase 11: Local ML Inference Integration

## Goal

Connect the trained Phase 8 TF-IDF + Logistic Regression artifact and Phase 9 fine-tuned DistilBERT artifact to the existing FastAPI v1 API. Both providers use one prediction contract and are selected explicitly per request. This phase does **not** select a production winner.

## What changes

- Adds a thread-safe, lazy-loading local model registry.
- Loads only repository-local artifacts; runtime model downloads are disabled.
- Implements `tfidf`, `distilbert`, and `both` inference selections.
- `both` is atomic: if either provider is unavailable, the request returns a structured 503 and does not return a partial result.
- Adds Pydantic response models for prediction outputs.
- Makes `/api/v1/model-info`, `/api/v1/health`, `/api/v1/metrics`, and `/api/v1/taxonomy` reflect local runtime and Phase 10 evidence.
- Preserves `/`, `/health/live`, `/health/ready`, `/api/v1/examples`, request-ID middleware, CORS and the common error envelope. `/health/ready` now reports actual model readiness rather than the old hard-coded `analysis=false`.
- Adds API tests and a real-artifact smoke test.
- Completes the existing frontend API client contract and renders live ranked intent predictions in the Ticket Workbench.

## Existing artifacts used

Default paths are repository-relative:

- `ml/artifacts/tfidf_logreg_baseline.joblib`
- `ml/artifacts/distilbert_intent_classifier/`
- `reports/model_comparison/model_selection_summary.json`

The model registry can override these paths through environment variables. No raw dataset, local review CSV, model weights, or secret is copied or staged by this phase.

The browser API client uses `NEXT_PUBLIC_SUPPORTIQ_API_URL`, defaulting to `http://127.0.0.1:8000`. The backend default CORS allowlist already includes `http://localhost:3000` and `http://127.0.0.1:3000`. For a different frontend origin, add that exact origin to `SUPPORTIQ_CORS_ORIGINS`; do not use `*`.

## Install / run

Use the existing project environment; do not reinstall or upgrade PyTorch as part of this phase. The current environment used by the project already contains the FastAPI, scikit-learn, joblib, PyTorch, Transformers and HTTP test dependencies. Extract the ZIP into its own folder outside the repository (for example, Downloads), then run the installer against the existing repo:

```powershell
Set-Location "D:\Downloads\SupportIQ_Phase11_Implementation"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run_phase11.ps1 -RepoRoot "D:\supportiq-nlp-intelligence" -CommitAndPush
```

The runner verifies local `main` exactly matches `origin/main` before touching files, and checks that the current Workbench matches the audited Phase 6 baseline. The `-CommitAndPush` switch stages only the Phase 11 allowlist, commits after all backend/frontend tests and real-model smoke checks pass, then pushes `main`. Omit the switch to validate without committing.

To start the API manually after the script completes, then start the frontend in a second terminal:

```powershell
Set-Location "D:\supportiq-nlp-intelligence\backend"
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the generated OpenAPI UI. Keep one Uvicorn worker for the local GPU setup; multiple workers create separate model copies and multiply RAM/VRAM use.

```powershell
Set-Location "D:\supportiq-nlp-intelligence\frontend"
$env:NEXT_PUBLIC_SUPPORTIQ_API_URL = "http://127.0.0.1:8000"
pnpm dev
```

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Local model readiness (`ready`, `degraded`, or `unavailable`) |
| GET | `/api/v1/model-info` | Load state, local artifact version fingerprint and runtime device |
| POST | `/api/v1/analyze` | Intent inference using `tfidf`, `distilbert`, or `both` |
| GET | `/api/v1/metrics` | Read-only Phase 10 held-out evaluation summary |
| GET | `/api/v1/taxonomy` | Intent labels from a loaded model artifact |
| GET | `/api/v1/examples` | Existing pending-curated-examples response |
| GET | `/health/live` and `/health/ready` | Existing health probes, preserved |

Request example:

```json
{
  "text": "I need help tracking my order because it has not arrived yet.",
  "model": "both"
}
```

`model` can be `tfidf`, `distilbert`, or `both`. The existing `decision_model` request field remains accepted only when `model` is `both`; Phase 11 echoes it as `decision_model_requested` and explicitly sets `decision_model_applied` to `false`, because business refinement is not implemented yet.

Response example (values shown are illustrative; actual intent and scores are generated at runtime):

```json
{
  "request_id": "request-id-from-middleware",
  "model_results": {
    "tfidf": {
      "model_version": "sha256:local-artifact-fingerprint",
      "intent": "track_order",
      "score": 0.91,
      "score_semantics": "uncalibrated_probability",
      "top_k": [
        {"intent": "track_order", "score": 0.91}
      ],
      "latency_ms": 0.4,
      "device": "cpu"
    }
  },
  "decision_model_requested": null,
  "decision_model_applied": false,
  "result_scope": "intent_classification_only",
  "status": "success",
  "note": "Only base intent classification is active..."
}
```

Scores are raw model probability outputs for ranking. They are **not calibrated confidence**, and no confidence threshold or automatic action is applied.

## Runtime environment variables

| Variable | Default | Meaning |
|---|---|---|
| `SUPPORTIQ_TFIDF_MODEL_PATH` | `ml/artifacts/tfidf_logreg_baseline.joblib` | Local TF-IDF artifact path; relative paths resolve from repository root |
| `SUPPORTIQ_DISTILBERT_MODEL_DIR` | `ml/artifacts/distilbert_intent_classifier` | Local DistilBERT directory; relative paths resolve from repository root |
| `SUPPORTIQ_DISTILBERT_DEVICE` | `auto` | `auto`, `cpu`, or `cuda`; explicit CUDA fails clearly if unavailable |
| `SUPPORTIQ_MODEL_MAX_LENGTH` | `128` | DistilBERT tokenization limit; allowed range 32–512 |
| `SUPPORTIQ_METRICS_PATH` | `reports/model_comparison/model_selection_summary.json` | Phase 10 published metrics summary |
| `NEXT_PUBLIC_SUPPORTIQ_API_URL` | `http://127.0.0.1:8000` | Frontend public API base URL; set before starting/building Next.js |

Do not point the joblib loader at untrusted files. Joblib/pickle artifacts must come from the project's trusted training pipeline.

## API error behavior

- Invalid body/text/model: HTTP 422 using the existing `{ "error": { ... } }` envelope. Submitted text is not echoed.
- Missing/unloadable requested artifact: HTTP 503 `MODEL_NOT_AVAILABLE`.
- Runtime predictor failure: HTTP 503 `MODEL_INFERENCE_FAILED`.
- For `both`, no one-model fallback and no partial response.
- No request text is logged or persisted by this layer.

## Scope boundaries

Phase 11 executes **intent classification only**. It does not yet perform:

- BUSINESS_OBJECT or transaction/order/date entity extraction;
- intent refinement or category mapping;
- P1–P4 priority scoring, reason codes, or `needs_review` policy;
- human review routing or real customer/account/payment actions.

The taxonomy endpoint exposes model intent labels only. It keeps issue categories empty until a separately validated intent-to-category mapping exists. P1–P4 are returned as reserved labels with `priority_policy_status=not_implemented`; they are not active decisions.

## Metrics provenance

`/api/v1/metrics` reads `reports/model_comparison/model_selection_summary.json`; it does not calculate or invent scores. It exposes the two recorded Macro F1 values and the held-out row count. The source dataset is Bitext synthetic/hybrid data, not verified production traffic. Phase 10's manual near-duplicate review was partial and assistant-assisted, not independent domain-expert validation. The API therefore reports `production_model_selected=null`.

## Validation performed by the runner

`run_phase11.ps1`:

1. Verifies the Git checkout is on `main`, matches `origin/main`, and contains Phase 10 checkpoint `2b15846`.
2. Refuses to overwrite an unclean working tree and checks the expected frontend baseline before changing files.
3. Copies every overwritten source file to a timestamped backup outside the repository.
4. Applies the local backend model providers, API routes/schemas, typed frontend response client and live prediction panel.
5. Compiles backend Python files and runs backend API/unit tests plus the existing ML regression suite.
6. Runs frontend TypeScript validation and a production Next.js build.
7. Runs real local inference through both model artifacts (both-model smoke test).
8. Checks Git whitespace and stages only the explicit 14-file Phase 11 allowlist.
9. Commits and pushes only when invoked with `-CommitAndPush`.

No local command is considered passed until its output is visible in the terminal. The assistant-side tests were isolated compatibility tests; the runner's Windows checks and real local artifact smoke test are the final environment-specific validation.

## Rollback

Before changing files, the runner creates a backup folder in `%TEMP%` and prints its path. To roll back, stop the API and restore the copies from that path to the same repository-relative paths. Remove newly created Phase 11 files that have no backup. If a commit was already pushed, use a reviewed revert commit; do not rewrite shared Git history.

## Package revision note

This package revision corrects the audited Workbench clear-handler anchor to preserve the existing blank line between `handleClear()` and the component `return` statement. The preflight remains read-only and verifies all frontend anchors before any project file is copied or modified.
