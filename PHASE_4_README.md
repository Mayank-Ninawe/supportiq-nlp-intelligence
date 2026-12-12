# SupportIQ — Phase 4 Implementation Pack

## Phase

Phase 4: Custom 3D, Motion and Interactive Visualization.

## What changes

The existing right-side guide panel in the Ticket Workbench is upgraded with an interactive Signal Prism. The Prism presents three stages:

1. Intent classification.
2. Business-detail extraction.
3. Rule-based priority explanation.

Users can select a stage using accessible HTML buttons or by clicking the corresponding 3D node. The active stage changes the prism's visual emphasis and the explanatory copy.

## Files in this pack

### New files

- `frontend/components/three/signal-prism.types.ts`
- `frontend/components/three/signal-prism-panel.tsx`
- `frontend/components/three/signal-prism-scene.tsx`
- `frontend/components/three/signal-prism.module.css`
- `docs/design/SIGNAL_PRISM_IMPLEMENTATION.md`
- `docs/design/MOTION_IMPLEMENTATION.md`
- `PHASE_4_README.md`

### Updated file

- `frontend/components/workbench/workbench.tsx`

The existing Workbench CSS, Phase 2 design tokens, Phase 2 preview, root layout and Next.js configuration are not replaced by this pack.

## Compatibility

- Existing SupportIQ Phase 1–3 repository.
- Next.js App Router without a `src/` directory.
- React 19.
- Existing `lucide-react` and CSS design tokens.
- Stable React Three Fiber v9 line, paired with React 19. Do not install the v10 alpha/beta line for this pack.

## Install dependencies

From `D:\supportiq-nlp-intelligence\frontend`:

```powershell
pnpm add three @types/three @react-three/fiber@^9.8.2 @react-three/drei motion gsap @gsap/react
```

`@react-three/fiber` v9 is the React 19-compatible major version. This pack intentionally does not use the v10 prerelease line.

## Apply the pack safely (Windows PowerShell)

```powershell
$root = "D:\supportiq-nlp-intelligence"
$zip = "$HOME\Downloads\SupportIQ_Phase_4_3D_Motion.zip"
$backup = Join-Path $env:TEMP "SupportIQ-Phase4-Backup"

New-Item -ItemType Directory -Force $backup | Out-Null
Copy-Item "$root\frontend\components\workbench\workbench.tsx" $backup -ErrorAction SilentlyContinue

Test-Path $zip
Expand-Archive -LiteralPath $zip -DestinationPath $root -Force
```

Review the updated Workbench and new files in VS Code before running the application.

## Run checks

```powershell
Set-Location "D:\supportiq-nlp-intelligence\frontend"
pnpm lint
pnpm exec tsc --noEmit
pnpm build
```

## Run the application

```powershell
pnpm dev
```

Open `http://localhost:3000`.

## Interaction checks

1. Confirm the Workbench still renders and the ticket form remains functional.
2. Confirm the Signal Prism appears in the right-side guide panel.
3. Select Intent, Details and Priority using the three HTML stage buttons.
4. Confirm the explanatory text and prism emphasis change with the selected stage.
5. Click the three 3D nodes and confirm they select the matching stage.
6. Drag the prism to rotate it. Zoom and pan should remain disabled.
7. Scroll the page normally. No section should pin the page or hijack scrolling.
8. Enable the operating-system Reduce Motion preference and reload. Automatic prism movement and the scroll reveal should be disabled; the stage buttons must still work.
9. Test at desktop, tablet and mobile widths.
10. Test a browser/device where WebGL is unavailable if possible; the fallback and HTML controls should remain understandable.

## Important functional boundary

The 3D visualization is explanatory only. It does not run a model, derive embeddings, display Transformer attention, analyze customer text, extract entities or calculate a priority. No prediction is fabricated. The backend and actual analysis pipeline will be connected in later phases.

## Git checkpoint

Only after all checks pass:

```powershell
Set-Location "D:\supportiq-nlp-intelligence"
git status --short
git add frontend/components/three frontend/components/workbench/workbench.tsx docs/design/SIGNAL_PRISM_IMPLEMENTATION.md docs/design/MOTION_IMPLEMENTATION.md PHASE_4_README.md
git commit -m "feat: add interactive SupportIQ signal prism"
git push origin main
```

## Definition of Done

- [ ] 3D scene loads client-side without breaking the page.
- [ ] Three stage nodes are clickable.
- [ ] HTML stage controls work with keyboard and screen readers.
- [ ] Active stage updates both scene emphasis and explanation.
- [ ] Constrained user drag rotation works; zoom and pan are disabled.
- [ ] Loading and WebGL fallback states are present.
- [ ] Reduced-motion preference disables automatic movement and scroll reveal.
- [ ] Scroll remains native and is not hijacked.
- [ ] Workbench input and model-mode controls still work.
- [ ] Desktop, tablet and mobile layouts are checked.
- [ ] ESLint, TypeScript and production build pass.
- [ ] Git commit and push complete.
