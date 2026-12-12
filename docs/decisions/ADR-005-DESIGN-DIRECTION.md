# ADR-005: SupportIQ Visual Direction

- **Status:** Accepted as the initial design direction
- **Decision:** Use a warm editorial workspace with carbon, paper and signal-lime accents; Instrument Sans for product copy; IBM Plex Mono for technical metadata.

## Context

SupportIQ serves support agents first. A generic AI dashboard, excessive gradients and decorative motion would reduce clarity and weaken product identity.

## Decision details

- Main interface: warm paper canvas, carbon text and precise dividers.
- Accent: signal lime used selectively for focus, selection and primary emphasis.
- Risk: muted alert colour with text labels.
- Typography: self-hosted Instrument Sans Variable and IBM Plex Mono.
- 3D: Signal Prism, used as an explanatory visual with a static fallback.
- Motion: restrained transitions, no scroll hijacking, reduced-motion support.

## Consequences

- Design tokens are centralized in `frontend/styles/tokens.css`.
- Global reset and accessibility basics are centralized in `frontend/styles/base.css`.
- Reusable design specimens are in `frontend/styles/components.css`.
- Advanced 3D and motion implementation is deferred to its dedicated phase.

## Revisit when

Usability checks, contrast audits, real product content or performance tests reveal a specific problem with this direction.
