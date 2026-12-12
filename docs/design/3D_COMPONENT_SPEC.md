# SupportIQ 3D Component Specification

## Component name

**Signal Prism**

## Product purpose

The Signal Prism visualizes the stages through which an unstructured customer message becomes structured, reviewable information. It is explanatory UI, not a model-interpretability claim.

## Conceptual layers

1. **Language layer:** original user message.
2. **Model layer:** selected classifier and predicted intent.
3. **Extraction layer:** business objects, identifiers, amounts and dates detected by configured extractors.
4. **Decision layer:** category mapping, rule-based priority and review state.

## Visual direction

- Architectural, translucent, cut-glass geometry.
- Restrained lime edge accents over carbon/paper surfaces.
- Thin technical annotations and restrained connecting lines.
- No generic glowing neural sphere or random floating particles.
- Use depth and geometry to communicate layered processing.

## Interaction model

- A selected pipeline layer may highlight its corresponding output region.
- Selecting an extracted entity may highlight its exact source span in the ticket.
- Model disagreement may be represented as two distinct paths, not merged into one implied truth.
- No automatic camera movement that competes with reading.
- Pointer parallax must be subtle and disabled for reduced-motion preferences.

## Truthfulness rules

- Do not label decorative geometry as an attention map, embedding space or hidden-state visualization unless actual data is computed and its method is documented.
- Do not imply that the 3D scene is a live view of Transformer attention.
- The scene may represent the processing architecture, but its labels must match the actual pipeline.

## Responsive fallback

- Desktop: interactive 3D scene where performance allows.
- Tablet: simplified scene with fewer animated layers.
- Mobile: static SVG or CSS illustration with the same labels and accessible text.
- WebGL unavailable: render the static fallback.

## Performance requirements

- Lazy-load the 3D scene.
- Cap device pixel ratio.
- Prefer demand-based rendering when idle.
- Pause when not visible.
- Reuse geometries and materials.
- Measure bundle size and frame rate before enabling complex effects.

## Planned implementation

Three.js, React Three Fiber and Drei. The 3D scene is implemented in a later frontend interaction phase; this phase establishes the art direction and behaviour contract only.
