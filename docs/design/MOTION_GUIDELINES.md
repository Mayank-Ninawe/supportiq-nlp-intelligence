# SupportIQ Motion Guidelines

## Purpose

Motion should communicate state, hierarchy or a relationship. It must not delay a support agent or turn the product into a cinematic landing page that fights the user's task.

## Motion principles

1. No scroll hijacking or forced scroll snapping.
2. No autoplaying decorative loops in the main workbench.
3. Avoid animating large amounts of text or data.
4. Use motion to clarify a transition, reveal a result or connect evidence to its source.
5. Every motion-led interaction must have a non-motion equivalent.

## Timing guidance

| Motion class | Starting range | Example |
|---|---:|---|
| Micro interaction | 120–160ms | Button hover/focus |
| Component state | 180–240ms | Tab or disclosure |
| Page transition | 200–280ms | Route content transition |
| 3D state transition | 350–600ms | Prism layer state |
| Scroll-linked scene | Driven by scroll | Limited, optional visual explanation |

These are design starting points, not a rule to force the same duration on every component.

## Easing

Prefer a restrained standard ease for controls and a smooth ease-out for entrance or state transitions. Avoid spring/bounce effects on operational controls.

## Reduced motion

Respect `prefers-reduced-motion`. In reduced-motion mode:
- Disable parallax and scroll-linked movement.
- Replace animated scene transitions with immediate state changes or static diagrams.
- Do not autoplay 3D rotation.
- Keep content and interaction fully available.

## Implementation ownership

Motion for React will own component-level transitions and gestures. GSAP ScrollTrigger will be reserved for a small number of explicitly designed scroll-linked scenes. CSS transitions are preferred for simple hover/focus states.

## Performance

- Animate transform and opacity where possible.
- Avoid continuous layout-affecting animation.
- Pause off-screen scenes.
- Keep one primary 3D canvas per page unless a measured need justifies more.
- Test on a mid-range laptop and mobile hardware.
