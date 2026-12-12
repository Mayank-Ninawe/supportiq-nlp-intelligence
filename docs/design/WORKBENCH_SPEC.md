# SupportIQ — Workbench Specification (Phase 3)

## Purpose

The workbench is the primary user-facing experience. It helps a customer-support agent prepare a customer message for analysis without requiring NLP knowledge.

## Primary user task

1. Open the Ticket Workbench.
2. Paste an original customer message or choose a clearly labelled example.
3. Select TF-IDF, DistilBERT or Compare Both.
4. Prepare the message.
5. In a later phase, receive a real analysis from the backend.

## Phase 3 implementation boundary

This phase implements the user-facing workbench shell and local input preparation only. It does not execute a trained model, call an API, fabricate predictions or display generated confidence scores. A successful local submission only confirms that the text passed the local minimum-length check and that a model mode has been selected.

## Input rules

- Minimum trimmed length: 12 characters.
- Maximum length: 5,000 characters.
- The input is held in React component state only.
- No localStorage, cookies, server submission or analytics call is made by the workbench.
- Example messages are illustrative product examples, not claimed to be dataset samples.

The 5,000-character limit is a frontend product decision for this phase. It must be aligned with the final backend request schema before API integration.

## Model selection

- `tfidf`: TF-IDF + Logistic Regression baseline.
- `distilbert`: Fine-tuned DistilBERT classifier.
- `both`: Compare the outputs from both classifiers.

Default selection is `both` to support the project's comparative purpose. The selection is currently local UI state only.

## Information hierarchy

1. Customer message input.
2. Example ticket selection.
3. Model selection.
4. Prepare action and clear local feedback.
5. A short explanation of the planned processing stages.
6. Planned output types: issue type, relevant details and suggested priority.

## Navigation

- Ticket Workbench is the only active product destination in Phase 3.
- Model Laboratory, Evaluation, Methodology and Help are shown as future destinations and are intentionally non-interactive until their pages are implemented.
- Design Foundation links to the existing internal `/design-system` preview.

## Responsive behaviour

- Desktop: persistent left navigation and two-column work area.
- Tablet: navigation becomes a horizontal strip; guidance panels reflow.
- Mobile: single-column layout, horizontal navigation and stacked model choices.
- No essential action depends on hover.

## Accessibility

- Semantic main, aside, nav, form and footer landmarks.
- Explicit textarea label and helper association.
- Model choices expose their selected state using `aria-pressed`.
- Feedback is announced using status/alert semantics.
- Focus visibility uses the existing global design-system rule.
- Reduced-motion preference is respected.

## Definition of Done

- Workbench renders at `/`.
- Existing `/design-system` route remains available.
- Sample ticket selection updates the textarea.
- User can edit and clear the message.
- Model mode can be selected and visibly identified.
- Empty/short input produces an accessible validation message.
- Valid input produces a truthful local-only preparation message.
- No prediction or model confidence is fabricated.
- Desktop, tablet and mobile layouts are inspected.
- TypeScript, lint and production build pass.
