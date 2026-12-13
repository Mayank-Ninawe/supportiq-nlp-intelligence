# SupportIQ — Phase 15: Production Deployment & Finalization

## Release intent and boundaries

Phase 15 prepares a repeatable public-demo deployment using:

- **Vercel** for the Next.js frontend (`frontend/` is the Vercel project root).
- **Render** for the FastAPI API in the Singapore region.
- **Hugging Face Hub private model repository** for the trained TF-IDF and DistilBERT inference artifacts.

The package does not claim that any external account has been connected or a live deployment exists. The owner must create/link the platform projects, publish the local model artifacts to a private Hub repository, enter the platform URLs/secrets, and run the deployed smoke test.

The app is a portfolio/demo deployment, not an approved processor for real customer-support PII. It has no authentication, durable rate limiting, database, or ticket persistence. Do not submit real customer records. Add an access-control and abuse-prevention layer plus a privacy/security review before real customer traffic.

## Why models are not in Git

The repository `.gitignore` excludes `ml/artifacts/`, joblib files, and model-weight formats. That is deliberate. This phase keeps large model files out of Git and out of the Vercel frontend. A private Hub repository holds the model artifacts; Render receives only a read-only/fine-grained Hub token and downloads a pinned revision to its persistent disk at runtime.

## Deployment architecture

```text
Browser
  |
  v
Vercel Next.js frontend (frontend/)
  | HTTPS; NEXT_PUBLIC_SUPPORTIQ_API_URL
  v
Render FastAPI service (Singapore; CPU)
  | read-only token; pinned model commit SHA
  v
Private Hugging Face model repository
  | snapshots stored under /var/data
  v
TF-IDF joblib + DistilBERT local files
```

The API service is configured for CPU inference. The local RTX 3050/CUDA device is not present on Render's CPU service. Keep one Uvicorn worker so each request-serving process does not load another copy of the model weights.

## 1. Publish model artifacts to a private Hugging Face repository

Use the same trusted local artifacts that passed the Phase 13/14 real-model smoke test:

- `ml/artifacts/tfidf_logreg_baseline.joblib`
- `ml/artifacts/distilbert_intent_classifier/`

Create a separate Hugging Face write token for the local upload, then set it only in the current PowerShell session. Do not paste it into chat or commit it.

```powershell
Set-Location "D:\supportiq-nlp-intelligence"
hf auth login

.\.venv\Scripts\python.exe deployment\scripts\publish_models_to_hub.py `
  --repo-id "<YOUR_HF_USERNAME>/supportiq-support-models"
```

The publisher creates the Hub repository as private, checks that it is private, uploads the TF-IDF artifact and only the DistilBERT inference config/tokenizer/weights. It deliberately excludes optimizer state, Trainer checkpoints, source datasets, and manual review CSVs. It prints the final full 40-character Hub commit SHA. Save that SHA; it is the immutable revision Render must download.

If the target repository already exists and is public, the script stops. Do not reuse a public model repo for this deployment.

## 2. Create the Render API from the Blueprint

1. Push the Phase 15 configuration commit to GitHub `main`.
2. In Render, choose **New → Blueprint** and connect `Mayank-Ninawe/supportiq-nlp-intelligence`.
3. Render detects the root `render.yaml`. Review the service before applying it.
4. The Blueprint creates one Python web service in Singapore, a 5 GB persistent disk mounted at `/var/data`, and a `1c-2g` compute plan (the Standard legacy tier).
5. Enter these variables in the Render service when prompted:
   - `HF_MODEL_REPO_ID`: the private Hub repo ID, e.g. `username/supportiq-support-models`.
   - `HF_MODEL_REVISION`: the full 40-character commit SHA from the upload script.
   - `HF_TOKEN`: a separate read-only/fine-grained token scoped to this private model repo.
   - `SUPPORTIQ_CORS_ORIGINS`: the exact Vercel origin after the frontend exists, plus local dev origins if desired, comma-separated. Example: `https://your-project.vercel.app,http://localhost:3000,http://127.0.0.1:3000`. Do not use `*`.
6. Confirm the Render disk is attached and the service is on a paid plan before the first deployment. The model downloader runs at service startup because Render persistent disks are not available to build/pre-deploy commands.
7. Watch the logs for `MODEL_SNAPSHOT_READY`, then `Uvicorn running on http://0.0.0.0:<port>`.

The `render.yaml` currently selects the `1c-2g` plan (1 CPU / 2 GB RAM; Standard legacy tier) and a 5 GB disk. On the current Render pricing page, that compute tier is listed at about **US$25/month** and persistent SSD storage at **US$0.25/GB/month** (about US$1.25/month for 5 GB), before taxes/other charges. The next 2 CPU / 4 GB tier is listed around US$85/month if the 2 GB service runs out of memory. Render lists 512 MB for its free web service; that is not a suitable target for this PyTorch + DistilBERT API. Monitor memory after the first model load; move to a larger plan if real service memory requires it. Check current pricing before applying the Blueprint.

## 3. Create the Vercel frontend project

1. In Vercel, import `Mayank-Ninawe/supportiq-nlp-intelligence`.
2. Set **Root Directory** to `frontend` and confirm the Next.js framework preset.
3. Keep the default install/build detection (pnpm is declared in `frontend/package.json`). Build command: `pnpm build`.
4. Add `NEXT_PUBLIC_SUPPORTIQ_API_URL` to Vercel **Production** and **Preview** environments. Its value is the HTTPS Render API base URL, e.g. `https://supportiq-api.onrender.com`.
5. Trigger a redeploy after changing environment variables. `NEXT_PUBLIC_` values are browser-visible configuration; never store `HF_TOKEN` or any other secret in Vercel frontend variables.
6. Copy the final Vercel production origin (scheme + hostname only). Return to Render and set `SUPPORTIQ_CORS_ORIGINS` to that exact origin plus local origins if required. Redeploy the Render API after changing CORS.

For this initial release, Vercel preview deployment URLs are not automatically wildcard-allowed. Add any stable preview origin explicitly or test the production deployment. The API rejects wildcard CORS configuration.

## 4. Verify the deployed API

After Render reports the service live and both providers appear available at `/api/v1/capabilities`, run:

```powershell
Set-Location "D:\supportiq-nlp-intelligence"

.\.venv\Scripts\python.exe deployment\scripts\smoke_production.py `
  --api-url "https://<YOUR-RENDER-SERVICE>.onrender.com" `
  --frontend-origin "https://<YOUR-VERCEL-PROJECT>.vercel.app"
```

The smoke test checks liveness, OpenAPI paths, both private model providers, policy/metrics provenance, exact CORS origin, standalone extraction, request-ID correlation, the integrated `/decide` endpoint, structured spans, priority and needs-review response fields. It uses only a synthetic example ticket.

Then run the Phase 14 browser acceptance checklist from `docs/integration/PHASE_14_FULLSTACK_INTEGRATION.md` against the deployed URLs. Keep that acceptance record separate from automated test output.

## 5. Release/rollback rules

- Promote the Vercel production domain only after the deployed API smoke and browser acceptance both pass.
- Keep `HF_MODEL_REVISION` pinned to the exact tested Hub commit. Model updates are explicit: upload, obtain a new commit SHA, update Render's variable, and redeploy.
- A bad frontend release can be rolled back through Vercel's deployment history.
- A bad API release can be rolled back through Render's deploy history; keep the prior model revision available in the private Hub repo.
- A persistent disk is single-instance and prevents zero-downtime deploys on Render. This is acceptable for the initial single-instance portfolio deployment but not a high-availability production architecture.
- Do not add model files, `.env` files, HF tokens, Vercel tokens, Render API keys, customer messages, or manual-review CSVs to Git.

## External gates still owned by the project owner

- Create/verify private Hugging Face model repo and upload the local artifacts.
- Create Render Blueprint and set secrets/real CORS origin.
- Create Vercel project, set root directory and public API URL.
- Confirm plan/cost before deploying.
- Run deployed API smoke.
- Complete Phase 14 manual browser acceptance against the deployed UI.
- Confirm public demo URL and final release checklist.

A repository commit only records deployment configuration. It does not itself deploy either service or prove production health.
