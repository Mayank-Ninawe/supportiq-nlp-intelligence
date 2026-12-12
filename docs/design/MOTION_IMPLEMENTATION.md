# SupportIQ — Motion Implementation (Phase 4)

## Motion principles

1. Clarity before novelty.
2. Motion communicates a state change or spatial relationship.
3. User actions are never delayed for an animation to finish.
4. Scrolling remains native and user-controlled.
5. Reduced-motion preferences are respected.

## Libraries

- **Motion for React** — stage-detail transitions and small interface state changes.
- **GSAP + ScrollTrigger** — a single subtle reveal on the Signal Prism panel when it enters the viewport.
- **React Three Fiber** — the procedural 3D scene and its low-amplitude object movement.

## Current timing targets

- Stage-detail transition: approximately 180 ms.
- Prism scroll reveal: approximately 420 ms.
- Prism idle movement: low-amplitude and continuous only when reduced motion is not requested.

These are implementation defaults, not global values to apply indiscriminately across the product.

## Scroll policy

- Native browser scrolling remains enabled.
- No scroll hijacking, forced horizontal scrolling, scroll snapping, or pinned full-screen sequence is used in this phase.
- ScrollTrigger only reveals the panel once as it approaches the viewport.

## Reduced motion

- The Motion hook reads the operating-system preference.
- Automatic 3D rotation and float are disabled.
- The Canvas uses demand rendering.
- GSAP reveal is skipped.
- CSS loading animation and interface transitions are disabled under `prefers-reduced-motion: reduce`.

## Future use

Additional page transitions and scroll-linked visual storytelling must be justified by a user task. They should be added only after performance and accessibility checks, not as decoration.
