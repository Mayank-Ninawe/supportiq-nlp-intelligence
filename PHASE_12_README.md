# SupportIQ — Phase 12 Implementation Package

Official roadmap phase: **Business Intelligence Engine**.

## Install

1. Extract this ZIP into a new folder outside the Git repository, for example `D:\Downloads\SupportIQ_Phase12_Implementation`.
2. Open Windows PowerShell and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\run_phase12.ps1 -RepoRoot "D:\supportiq-nlp-intelligence" -CommitAndPush
```

The runner requires a clean `main` branch exactly matching `origin/main` at the official Phase 11 checkpoint `7a03787`. It refuses to overwrite existing Phase 12 targets or continue if the inspected Phase 11 integration anchors differ.

## Runner checks

- read-only Git and source preflight;
- timestamped backup outside the repository;
- route/schema integration and taxonomy update;
- migration of the existing Phase 11 taxonomy regression test to the Phase 12 contract (with backup/rollback);
- Python compilation;
- complete backend test suite;
- Phase 8–10 ML regression suite;
- real local TF-IDF + DistilBERT decision smoke test;
- Git diff check and explicit 11-file staging allowlist;
- commit/push only after all checks pass.

On a failure before commit, the runner attempts automatic rollback from the printed backup directory. If a commit succeeds but push fails, the local commit is preserved; inspect Git state and push that commit rather than rerunning the installer.

## New endpoints

- `POST /api/v1/decide`
- `GET /api/v1/decision-policy`

The existing `/api/v1/taxonomy` endpoint is updated to publish the SupportIQ category list and `implemented_v1` policy status. Existing `/analyze` and `/extract` endpoints are preserved.

Read `docs/ml/PHASE_12_BUSINESS_INTELLIGENCE.md` for the complete taxonomy, refinement rules, priority policy, needs-review behavior, limitations, and testing details.

## Important policy constraints

- The 27-intent to 11-category mapping is manually authored SupportIQ taxonomy v1; it is not a learned category model or independently validated source-dataset ground truth.
- Classifier outputs remain uncalibrated. Ranking margin is only a review heuristic.
- When both models disagree and no explicit `decision_model` is supplied, the final intent remains unresolved and requires review.
- P1 security signals require human verification; no automatic action is executed.
- Priority policy and bounded negation/resolution cues require domain-owner review before production use.
- No production classifier winner is selected by this phase.

## Regression contract migration

Phase 12 changes `/api/v1/taxonomy` from the Phase 11 placeholder contract (`priority_policy_status=not_implemented`, empty categories) to the versioned SupportIQ policy v1 contract (`priority_policy_status=implemented_v1`, 11 manually authored categories, and P1-P4 priority levels). The existing `backend/tests/test_phase11_inference.py` is updated as part of the same transactional installer so it continues to test runtime-backed intent labels while asserting the new official taxonomy response. The installer backs up this test file and restores it on rollback.
