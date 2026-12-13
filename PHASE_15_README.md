# SupportIQ — Official Phase 15 Package

**Roadmap phase:** Phase 15 — Production Deployment & Finalization
**Required base checkpoint:** `7659775` (Phase 14, `main`)
**Target branch:** `main`

## Install

1. Download and extract this ZIP outside the repository, e.g. `D:\Downloads\SupportIQ_Phase15_Implementation`.
2. Open PowerShell in the extracted package folder.
3. Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\run_phase15.ps1 -RepoRoot "D:\supportiq-nlp-intelligence" -CommitAndPush
```

The runner requires a clean local `main` exactly matching `origin/main` at Phase 14 checkpoint `7659775`. It validates the package payload and source anchors, creates a timestamped backup, applies the deployment configuration, validates local model artifacts without staging them, runs regression/frontend/deployment checks, and commits/pushes only after all gates pass.

## What this phase adds

- Root Render Blueprint for one Singapore-region FastAPI CPU service, 5 GB persistent model cache, explicit secret prompts, and health checks.
- Private Hugging Face Hub artifact-publish helper and pinned-revision runtime downloader.
- CPU-only PyTorch deployment requirements; no GPU hardware is assumed in Render.
- Vercel Next.js deployment config and tracked frontend public API URL template.
- Production API smoke script for model availability, CORS, extraction, decision, request IDs, policy, and metrics provenance.
- Deployment documentation, cost notes, release gates, and rollback guidance.
- Static deployment contract tests.

## Automated gates

1. Exact Phase 14 Git checkpoint and clean `main` preflight.
2. Package/payload/source-anchor validation.
3. Timestamped backup and controlled apply.
4. Python compilation for deployment scripts.
5. Full backend pytest suite.
6. Phase 8–10 ML regression suite.
7. Frontend ESLint, TypeScript and production Next.js build.
8. Render/Vercel/Hugging Face deployment configuration validation.
9. Local presence checks for both trusted model artifacts (files are not copied/staged).
10. Exact staging allowlist, commit and push.

These checks validate deployment configuration and local artifacts. They do not create external accounts, upload models to Hugging Face, enter Render secrets, create the Vercel project, or claim that a live URL exists. Those are documented owner-operated steps.

## Important constraints

- Model weights remain outside GitHub and the Vercel bundle.
- Hugging Face model repository must be private; use a write token locally and a separate read-only/fine-grained token in Render.
- Render inference is CPU-only, unlike the local RTX 3050 CUDA smoke environment.
- The configured Render Standard plan is 1 CPU / 2 GB RAM; observe memory and upgrade if needed.
- The current app has no authentication or durable rate limiting. It is a portfolio/demo service, not a real-customer PII processing system.
- No database, ticket persistence, model retraining or automatic customer action is introduced.
- Vercel Production and Preview API URL values are public browser config, never secrets.
- Exact production CORS origin must be entered in Render; wildcard CORS is not allowed.
- Phase 14 browser acceptance remains a separate UX gate and must pass before public release promotion.

## Rollback

The runner prints a backup path in `%TEMP%`. If validation fails before commit, it restores overwritten files and removes newly created files. If commit succeeds but push fails, the runner preserves the local commit; inspect Git status and push that same commit rather than rerunning the installer blindly.
