# SupportIQ — Phase 2 Design System Pack

This archive is intended to be extracted into the existing repository root:

`D:\supportiq-nlp-intelligence`

## What it changes/adds

- Replaces `frontend/app/globals.css` with Tailwind v4 + self-hosted font imports and project CSS imports.
- Replaces `frontend/app/layout.tsx` with SupportIQ metadata and root layout.
- Adds `frontend/styles/tokens.css`, `base.css` and `components.css`.
- Adds a visual design-system preview at `/design-system`.
- Adds a custom SVG brand mark.
- Adds design specifications and ADR documentation.

It does not replace `frontend/app/page.tsx`, so the default home page remains untouched during this design-system phase. The main Workbench is a later phase.

## 1. Install design-system dependencies

From `D:\supportiq-nlp-intelligence\frontend`:

```powershell
pnpm add @fontsource-variable/instrument-sans @fontsource/ibm-plex-mono lucide-react
```

These fonts are self-hosted from package assets; the browser does not need to fetch fonts from Google at runtime.

## 2. Apply the archive

Extract the archive contents into `D:\supportiq-nlp-intelligence`, preserving folder structure and allowing overwrite of the two named app files:

- `frontend/app/globals.css`
- `frontend/app/layout.tsx`

No other existing app files should be deleted.

## 3. Verify

From `D:\supportiq-nlp-intelligence\frontend`:

```powershell
pnpm exec tsc --noEmit
pnpm lint
pnpm build
pnpm dev
```

Open:

`http://localhost:3000/design-system`

## 4. What is intentionally not included yet

- Main Workbench page implementation.
- Application sidebar and full route navigation.
- Motion for React / GSAP packages.
- Three.js / React Three Fiber scene implementation.
- ML, API or mock prediction integration.

Those are separate later phases. This phase sets the visual rules and a browser-verifiable specimen page.
