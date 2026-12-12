# SupportIQ Accessibility Requirements

## Keyboard

- All interactive elements must be reachable and usable by keyboard.
- Focus must be visible and not hidden by sticky headers or overlays.
- Use semantic buttons, links, labels and form controls.
- Do not implement hover-only access to critical information.

## Visual

- Use readable body text and sufficient contrast.
- Colour must not be the only indicator of priority, error or status.
- Preserve zoom and text resizing.
- Avoid essential text embedded in images or 3D scenes.

## Motion

- Respect `prefers-reduced-motion`.
- Provide static equivalents for animated and 3D content.
- Never force scroll movement or continuously animate operational data.

## Forms

- Every form control has a programmatic and visible label.
- Validation errors are associated with the relevant input.
- Instructions explain required format and constraints.
- Loading and success/error states are announced accessibly where appropriate.

## 3D and charts

- Provide an accessible text summary of the information represented.
- Do not require interacting with a 3D object to access core analysis results.
- Provide keyboard-accessible controls where 3D interaction is meaningful.
- Confusion matrices and charts must have accessible labels or tabular alternatives.

## Verification

Test keyboard-only navigation, browser zoom, reduced motion, contrast and a screen reader during frontend implementation. Target WCAG 2.2 AA as the design goal; document any known gaps rather than claiming conformance without an audit.
