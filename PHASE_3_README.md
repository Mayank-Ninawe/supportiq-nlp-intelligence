# SupportIQ — Phase 3 Implementation Pack

## Phase

Phase 3: Frontend Core Development — user-first Ticket Workbench.

## Files in this pack

- `frontend/app/page.tsx` — replaces the default Next.js homepage with the SupportIQ workbench route.
- `frontend/components/workbench/workbench.tsx` — interactive input, sample tickets, model-mode selector and local validation.
- `frontend/components/workbench/workbench.module.css` — responsive workbench styling that uses the existing Phase 2 design tokens.
- `docs/design/WORKBENCH_SPEC.md` — implementation and acceptance specification.

## Compatibility assumptions

This pack is designed for the SupportIQ repository established in Phases 1 and 2:

- Next.js App Router without a `src/` directory.
- Existing root `frontend/app/layout.tsx` and `frontend/app/globals.css` remain unchanged.
- Existing Phase 2 CSS variables are available globally, including `--sq-canvas`, `--sq-carbon`, `--sq-paper`, `--sq-signal`, `--sq-font-body`, `--sq-font-data`, spacing, radius and motion tokens.
- `lucide-react` is already installed from Phase 2.

Do not replace `layout.tsx`, `globals.css`, design tokens, design-system page, `package.json` or lockfile with this pack.

## Install on Windows PowerShell

1. Download `SupportIQ_Phase_3_Frontend_Core.zip` into Downloads.
2. Open PowerShell.
3. Run the backup commands below.
4. Extract the ZIP into the repository root.
5. Run lint, TypeScript and production build checks.

```powershell
$root = "D:\supportiq-nlp-intelligence"
$backup = Join-Path $env:TEMP "SupportIQ-Phase3-Backup"
New-Item -ItemType Directory -Force $backup | Out-Null

Copy-Item "$root\frontend\app\page.tsx" $backup -ErrorAction SilentlyContinue

$zip = "$HOME\Downloads\SupportIQ_Phase_3_Frontend_Core.zip"
Test-Path $zip
Expand-Archive -LiteralPath $zip -DestinationPath $root -Force
```

## Run checks

```powershell
Set-Location "D:\supportiq-nlp-intelligence\frontend"
pnpm lint
pnpm exec tsc --noEmit
pnpm build
```

## Run the workbench

```powershell
pnpm dev
```

Open `http://localhost:3000`.

The internal design preview remains at `http://localhost:3000/design-system`.

## Functional boundary

The Phase 3 workbench does not yet call FastAPI and does not execute either ML model. The button validates and prepares input locally, then explicitly says that no prediction was generated. Mock analysis integration belongs to a later phase.

## Git checkpoint

After all checks and visual inspection pass:

```powershell
Set-Location "D:\supportiq-nlp-intelligence"
git status --short
git add frontend/app/page.tsx frontend/components/workbench docs/design/WORKBENCH_SPEC.md PHASE_3_README.md
git commit -m "feat: build SupportIQ ticket workbench"
git push origin main
```
