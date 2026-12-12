# SupportIQ Design System

## 1. Design intent

The design system supports a user-first customer-support analysis workspace. The primary user is a support agent or analyst. The interface should make ticket analysis understandable without requiring ML expertise.

## 2. Design principles

1. **Clarity before novelty:** every component must help the user understand or act.
2. **Evidence before confidence:** show source text, model outputs and business-rule evidence honestly.
3. **One primary action per region:** avoid competing calls to action.
4. **Progressive disclosure:** advanced model details live in the Model Lab and evaluation areas.
5. **Quiet precision:** use consistent geometry, restrained borders and generous spacing.
6. **Accessible by default:** keyboard access, visible focus, readable contrast and reduced-motion support.

## 3. Colour tokens

| CSS variable | Value | Role |
|---|---|---|
| `--sq-carbon` | `#151B19` | Primary dark ink |
| `--sq-carbon-raised` | `#202925` | Raised dark surface |
| `--sq-paper` | `#F1F0E9` | Page canvas |
| `--sq-panel` | `#FBFAF6` | Content panel |
| `--sq-signal` | `#C9F36B` | Main brand accent |
| `--sq-alert` | `#D66E52` | Critical or destructive emphasis |
| `--sq-success` | `#47765D` | Positive status |
| `--sq-warning` | `#BD8533` | Warning status |
| `--sq-info` | `#567B8B` | Informational status |
| `--sq-line` | `#D9DBD1` | Default border |

Status must never be conveyed by colour alone. Use text and/or icons with colour.

## 4. Typography

- Body and interface: Instrument Sans Variable, weights 400–700.
- Technical metadata: IBM Plex Mono, weights 400 and 500 initially.
- Body default: 15px with approximately 1.55 line-height.
- Long-form reading width: target 60–75 characters per line.
- Large display headings use tight tracking sparingly; interface labels use compact mono uppercase.

## 5. Spacing

Base unit: 4px. Token scale:

`4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96px`.

Use 8px or 12px for compact internal gaps, 16px or 24px for component spacing and 32px or more between major sections.

## 6. Radius and elevation

- Small control radius: 6px.
- Standard control/card radius: 10–14px.
- Large feature surface: 18–24px.
- Pill radius only for compact status tags.
- Shadows are subtle and reserved for meaningful elevation; use borders for most separation.

## 7. Layout

- Desktop content maximum: approximately 1200px.
- Desktop application sidebar target: 248px.
- Topbar target height: 68px.
- Tablet: collapse secondary panels and preserve a single readable content column.
- Mobile: single-column flow; avoid horizontal scrolling for core tasks.
- Ticket input and analysis result take precedence over decorative visuals.

## 8. Component rules

### Buttons

- Primary: carbon surface with high-contrast light text.
- Accent: signal lime for a meaningful positive/primary accent action, not every button.
- Secondary: transparent or panel surface with visible border.
- Quiet: text-level action.
- Destructive: alert semantic colour and explicit wording.
- Minimum interactive target: aim for 44px height.

### Inputs

- Every field has a visible label.
- Placeholder text supplements, never replaces, the label.
- Focus state uses a visible border and focus ring.
- Validation error includes a text explanation.

### Cards

- Use cards to group related information, not as a default wrapper for everything.
- Prefer a clear section heading and divider over nested card stacks.

### Status indicators

- Always combine status colour with a label.
- Distinguish `DEMO DATA`, `NEEDS REVIEW`, `READY` and `ERROR` states.

### Analysis results

- Display predicted intent, problem category and priority prominently.
- Show extracted entities with type labels.
- Make rule evidence and model disagreement inspectable.
- Distinguish model predictions from deterministic business-rule outputs.

## 9. Iconography

Use Lucide React outline icons. Keep stroke weight consistent. Icons should accompany text or represent universally understood actions; avoid obscure icon-only controls without accessible names.

## 10. Implementation tokens

The source of truth is `frontend/styles/tokens.css`. Global resets live in `frontend/styles/base.css`. Shared visual primitives live in `frontend/styles/components.css`. Avoid re-declaring brand colours or spacing ad hoc in page components.
