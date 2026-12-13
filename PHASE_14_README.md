# SupportIQ — Official Phase 14 Package

**Roadmap phase:** Phase 14 — Full-stack Integration & Testing  
**Required base checkpoint:** `f446169` (Phase 13, `main`)  
**Target branch:** `main`

## Install

1. Download and extract this ZIP outside the repository, e.g. `D:\Downloads\SupportIQ_Phase14_Implementation`.
2. Open PowerShell in the extracted folder.
3. Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\run_phase14.ps1 -RepoRoot "D:\supportiq-nlp-intelligence" -CommitAndPush
```

The runner fetches `origin/main` and requires a clean local `main` exactly matching the official Phase 13 checkpoint. It verifies source anchors before writing anything, backs up changed files to `%TEMP%`, applies the patch, runs tests/build/smoke checks and commits/pushes only after every automated check passes.

## What this phase does

- Adds strict typed frontend contracts for `/api/v1/capabilities` and `/api/v1/decide`.
- Connects the existing Workbench to the complete business-intelligence decision endpoint.
- Renders classifier outputs, intent/category, P1–P4 priority, extracted business objects/slots/signals, exact source spans, policy explanations and needs-review flags.
- Preserves the existing UI foundation and 3D Signal Prism; it does not redesign the app.
- Adds full-stack API contract tests and a real local-model integration smoke script.
- Updates the root README milestone.

## Automated gates

1. Git and exact Phase 13 checkpoint preflight.
2. Source-anchor and target-path validation.
3. Timestamped backup and controlled apply.
4. Python compilation.
5. Full backend pytest suite.
6. Phase 8–10 ML regression suite.
7. Frontend ESLint, TypeScript check and production build.
8. Real local TF-IDF + DistilBERT smoke across capabilities, analyze, extract, decide, decision policy and metrics.
9. Git diff checks and exact nine-file staging allowlist.
10. Commit and push, only with `-CommitAndPush`.

A successful package-side test or extraction is not a Phase 14 completion. Completion requires the user's Windows runner output, successful real local-model smoke, commit/push and a clean Git checkpoint. Manual browser acceptance is a separate final UX verification and is documented in `docs/integration/PHASE_14_FULLSTACK_INTEGRATION.md`.

## Important constraints

- Model weights/artifacts are not included in this ZIP. The trusted local repository artifacts and existing `.venv` are required.
- No dependencies are upgraded or reinstalled by the runner.
- Model scores remain uncalibrated probabilities for ranking.
- Business categories and priority are manually authored policy v1, not ground truth.
- `needs_review=true` must be respected; no customer action is automated.
- No database, auth or production deployment is added.

## Rollback

The runner prints a backup path in `%TEMP%`. If validation fails before commit, it restores previous files and removes newly added files. If push fails after commit, it preserves the local commit and prints the hash for a safe retry; do not rerun the installer blindly.
