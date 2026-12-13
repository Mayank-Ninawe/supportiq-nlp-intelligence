# SupportIQ — Phase 14: Full-stack Integration & Testing

## Objective

Connect the existing Next.js Workbench to the Phase 11–13 FastAPI services and expose the complete, explainable business-intelligence result. Preserve the existing visual design and use the current local model artifacts; do not retrain models or select a production winner.

## Integrated request flow

1. The browser checks `/health/ready` and `/api/v1/capabilities` to report API and model availability.
2. The user submits the original customer message from the Workbench.
3. The frontend sends one typed request to `POST /api/v1/decide` with `text` and the selected `model` (`tfidf`, `distilbert`, or `both`).
4. FastAPI runs the selected classifier provider(s), Phase 11 extraction, Phase 12 intent refinement, category mapping, priority policy and needs-review rules.
5. The Workbench renders the returned model predictions, base/final intent, issue category, priority, extraction evidence, exact source spans, reasons, policy versions and review flags.

The full decision response already embeds the extraction evidence. The UI does not issue duplicate `/extract` requests for the same ticket. The standalone `POST /api/v1/extract` endpoint remains independently tested.

## Frontend changes

- Extend `frontend/lib/supportiq-api.ts` with strict runtime validation and typed contracts for `/api/v1/capabilities` and `/api/v1/decide`.
- Update the existing Workbench to call `/decide`, reflect live capability status and distinguish complete decisions from decisions that require human review.
- Add `business-decision-results.tsx` and its CSS module for structured, accessible result rendering.
- Preserve the existing Next.js routes, design tokens, 3D Signal Prism and existing model-mode selector.
- Display classifier scores as uncalibrated ranking probabilities, not calibrated confidence.
- Display policy categories and priorities as manually authored rules; no automatic customer/account/payment action is executed.

## Automated validation

The Phase 14 runner executes:

- Full backend pytest suite, including Phase 14 API contract tests.
- Phase 8–10 ML utility regression tests.
- Frontend ESLint.
- Frontend TypeScript `--noEmit` check.
- Production Next.js build.
- Real-artifact ASGI smoke through the local TF-IDF and DistilBERT artifacts, including `/analyze`, `/extract`, `/decide`, `/capabilities`, `/decision-policy` and `/metrics`.
- Git whitespace validation, exact staging allowlist, commit and push.

The API smoke runs through FastAPI `TestClient`; it does not claim to be a browser automation test. A manual browser acceptance pass is still required before treating the full-stack UX as user-verified.

## Manual browser acceptance

Start the backend in one PowerShell terminal:

```powershell
Set-Location "D:\supportiq-nlp-intelligence\backend"
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```powershell
Set-Location "D:\supportiq-nlp-intelligence\frontend"
$env:NEXT_PUBLIC_SUPPORTIQ_API_URL = "http://127.0.0.1:8000"
pnpm dev
```

Open `http://localhost:3000` and verify:

1. The header reports API connectivity and model availability.
2. Select the duplicate-payment example and submit it with `Compare both`.
3. The result panel displays both model outputs, final intent/category, priority, extraction counts, matched spans and policy reasons.
4. A `Human review required` status is shown when `needs_review=true`; do not interpret P1–P4 as an automated action.
5. Switch to a single model and submit again; only that provider should be represented in the response.
6. Change the text after a result; stale results and feedback clear. `Clear` resets the input and current result.
7. Stop the backend and refresh; the UI must report API offline without fabricating a result.
8. Restart the backend and verify the UI reconnects after reload.
9. Check a narrow viewport for horizontal overflow and usable result sections.

Record the manual browser result separately; the installer does not claim it has been completed.

## Scope boundaries

- No database, authentication, ticket persistence or customer-action execution.
- No model retraining, calibration, production model selection or new model threshold.
- No production deployment; that remains official Phase 15.
- No customer message or extracted identifiers are persisted by this integration.

## Rollback

The runner creates a timestamped backup outside the repository before applying any changes. If a validation step fails before commit, it restores overwritten files and removes files created by this package. If a commit was created but pushing fails, the runner preserves the commit and prints its hash; inspect the branch and push that same commit rather than rerunning the installer.
