\
# SupportIQ — Phase 13 Implementation Package

Official roadmap phase: **FastAPI Backend Development**.

## Install

1. Extract this ZIP outside the repository, for example `D:\Downloads\SupportIQ_Phase13_Implementation`.
2. Open PowerShell and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\run_phase13.ps1 -RepoRoot "D:\supportiq-nlp-intelligence" -CommitAndPush
```

The runner requires a clean local `main` branch exactly matching `origin/main` at Phase 12 checkpoint `c8dc650`. It backs up the modified files before installing and refuses to overwrite existing Phase 13-only files.

## What this phase adds

- `GET /api/v1/capabilities` for a live backend module/provider/endpoint inventory.
- OpenAPI tag descriptions for all API modules.
- Request correlation and timing headers: `X-Request-ID`, `X-Process-Time-Ms`.
- Safe response headers for customer-content privacy and MIME handling.
- CORS exposure for operational headers.
- Updated legacy backend tests plus comprehensive Phase 13 API contract tests.
- An end-to-end ASGI smoke test using both trusted local classifier artifacts.

Phase 11 `/analyze` and `/extract` and Phase 12 `/decide` remain the core API services. They are reused, not duplicated.

## Runner checks

1. Git preflight and exact Phase 12 checkpoint verification.
2. Read-only source anchor and target-file preflight.
3. Timestamped backup outside the repository.
4. Install the capability schema/route, operational API contract changes, tests, and docs.
5. Python compilation.
6. Full backend pytest suite.
7. Phase 8–10 ML regression suite.
8. Real local TF-IDF + DistilBERT API smoke test covering `/analyze`, `/extract`, and `/decide`.
9. Diff checks and exact 10-file staging allowlist.
10. Commit and push only after every check passes.

If validation fails before commit, the runner resets only its staged allowlist entries and restores pre-Phase-13 files from the printed backup directory. If a commit succeeds but push fails, the local commit is preserved; inspect Git status and push that commit rather than rerunning the installer.

## Operational notes

- Model files are not included in the ZIP. Existing trusted artifacts are required for the real-model smoke test.
- No dataset or model weights are copied or staged.
- No production model is selected.
- Policy/taxonomy are manually authored v1 and still require domain-owner validation.
- This phase does not deploy the application; deployment belongs to Phase 15.
