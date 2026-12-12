# SupportIQ UI/UX Specification

## 1. Primary audience

Customer-support agents and support analysts. Recruiters and technical reviewers are secondary audiences who can inspect the Model Lab and Methodology sections.

## 2. Primary user goal

Understand a customer complaint and receive a structured, reviewable analysis with minimal effort.

## 3. Core workflow

1. User opens the analysis workbench.
2. User pastes a customer message or chooses an example.
3. User selects TF-IDF, DistilBERT or Compare Both.
4. User submits the ticket.
5. The interface shows loading and service states without blocking navigation unnecessarily.
6. The result presents intent, category, priority and extracted information.
7. User can inspect why a rule fired, see model disagreement and review uncertainty.

## 4. Information architecture

| Route | Audience need | Main content |
|---|---|---|
| `/` | Analyze a ticket | Input, model choice, result and next action |
| `/model-lab` | Understand model differences | A/B comparison, model versions and prediction differences |
| `/evaluation` | Inspect quality | Accuracy, precision, recall, macro F1, confusion matrices and class-level results |
| `/methodology` | Understand the system | Dataset, training, extraction, priority logic and limitations |
| `/help` | Complete a task | Examples and short guidance |
| `/privacy` | Understand data handling | What is processed, retained and logged |
| `/design-system` | Internal design validation | Design tokens and component specimens; not a primary user destination |

## 5. User-first hierarchy

The default workbench must prioritize:

1. Clear page title and one-sentence explanation.
2. Large, labelled message input.
3. Example ticket affordances.
4. Model selection with concise explanation.
5. One obvious Analyze action.
6. Results with plain-language labels.
7. Optional technical details progressively disclosed.

Do not put confusion matrices, training parameters or long ML explanations on the default workbench.

## 6. Analysis result hierarchy

- Primary intent: what the classifier predicts.
- Category: taxonomy mapping from the predicted intent.
- Priority: business-rule result with reason and rule identifier.
- Entities: source spans and entity types.
- Secondary signals: independently detected evidence.
- Model confidence: shown only with calibrated/qualified explanation.
- Needs review: explicit state for low-confidence, conflicting or high-risk cases.

Do not imply that a rule-based priority is a Transformer prediction.

## 7. 3D placement

The Signal Prism is a supporting explanation visual, not the primary control. It must never occupy more space than the ticket input or result content on the main workflow. It may be collapsed or replaced with a static diagram on small screens or reduced-motion settings.

## 8. Empty, loading and error states

- Empty: show a concise instruction and sample ticket choices.
- Loading: show progress language and a restrained visual state; no fake percentage unless measurable.
- API unavailable: explain that analysis could not be completed and offer retry.
- Model unavailable: identify which model could not run; do not fabricate a response.
- Invalid text: show field-level guidance.
- No extraction: state that no configured entities were detected; do not imply the text contains none in an absolute sense.

## 9. Mobile behaviour

- Single-column layout.
- Keep ticket text and Analyze action visible and usable.
- Collapse decorative 3D to a static compact representation.
- Use touch targets around 44px or larger.
- Avoid hover-only disclosure and horizontal table overflow.

## 10. Success criteria

A first-time support user should be able to identify where to paste a complaint, how to choose a model and where to find the result without reading the methodology page.
