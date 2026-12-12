# SupportIQ — Signal Prism Implementation (Phase 4)

## Purpose

The Signal Prism is an interactive visual explanation of the planned SupportIQ analysis pipeline. It is not a prediction engine, a model confidence display, or a visualization of hidden Transformer attention.

## Pipeline stages

1. **Intent** — a selected text classifier predicts a base intent.
2. **Details** — independent extraction logic identifies business objects and structured slots.
3. **Priority** — configurable business rules produce a suggested priority with visible reasons.

The three stages can be selected using the HTML controls or by clicking their corresponding 3D nodes. The HTML controls remain the accessible keyboard and screen-reader interface.

## Implementation

- React Three Fiber renders a procedural Three.js scene; no external GLB asset is required.
- The central object is a custom triangular frustum with layered planes, an inner geometry, an orbit and three connected stage nodes.
- React state controls the active stage and updates the scene's visual emphasis and explanatory copy.
- The scene is loaded client-side with `next/dynamic` and `ssr: false` so browser-only WebGL code is not evaluated during server rendering.
- A loading state and Canvas fallback keep the panel understandable while the scene loads or when WebGL cannot be created.
- Drei provides the line and constrained orbit-control helpers.

## Motion behaviour

- The prism has slow, low-amplitude rotation and vertical movement.
- Users may rotate the scene by dragging; zoom and pan are disabled.
- Stage detail copy changes with a short Motion transition.
- GSAP ScrollTrigger applies one small reveal when the panel enters the viewport. It does not pin the page, intercept the wheel, or replace native scrolling.
- `useReducedMotion` disables automatic 3D movement and the GSAP reveal. CSS also disables the loading animation and button transitions when the operating system requests reduced motion.

## Accessibility

- The Canvas is marked decorative for assistive technology because the stage controls provide the same information and interaction.
- Each stage is an HTML button with an accessible name and `aria-pressed` state.
- Stage detail changes are announced politely.
- Keyboard users can select all stages without interacting with the 3D canvas.
- Focus indicators remain visible.

## Performance choices

- The scene is dynamically imported and split into its own client chunk.
- Device pixel ratio is capped at 1.35.
- No post-processing, shadows, imported model textures or physics are used.
- The scene uses a small number of meshes and line segments.
- Reduced-motion mode uses demand rendering and disables auto movement.

## Honest product boundary

The scene explains the intended architecture only. It does not inspect real ticket text, produce embeddings, expose model attention, run either classifier, extract entities, or calculate priority. Those capabilities will be connected in later phases through the backend and trained models.
