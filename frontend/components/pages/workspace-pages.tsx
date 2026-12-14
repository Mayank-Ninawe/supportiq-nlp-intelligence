import type { ReactNode } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { sampleTickets } from "../../lib/sample-tickets";
import {
  evaluationMetrics,
  evaluationSources,
  localBenchmarks,
  pairedEvaluation,
} from "../../lib/evaluation-snapshot";
import ModelLabRuntime from "./model-lab-runtime";
import styles from "./workspace-pages.module.css";

function PageIntro({
  kicker,
  title,
  emphasis,
  description,
  stamp,
}: {
  kicker: string;
  title: string;
  emphasis?: string;
  description: string;
  stamp: string;
}) {
  return (
    <header className={styles.intro}>
      <div>
        <span className={styles.kicker}>{kicker}</span>
        <h1>
          {title}
          {emphasis ? <> <em>{emphasis}</em></> : null}
        </h1>
        <p className={styles.introText}>{description}</p>
      </div>
      <div className={styles.introStamp}>{stamp}</div>
    </header>
  );
}

function SectionHeading({
  index,
  title,
  description,
  id,
}: {
  index: string;
  title: string;
  description?: string;
  id?: string;
}) {
  return (
    <div className={styles.sectionHeading}>
      <div>
        <span className={styles.sectionIndex}>{index}</span>
        <h2 id={id}>{title}</h2>
      </div>
      {description ? <p>{description}</p> : null}
    </div>
  );
}

function SourceNote({ children }: { children: ReactNode }) {
  return <p className={styles.source}>Source: {children}</p>;
}

export function ModelLaboratoryPage() {
  return (
    <>
      <PageIntro
        kicker="01 / MODEL LABORATORY"
        title="Two classifiers."
        emphasis="One open decision."
        description="A technical view of the selectable intent providers and their live runtime state. Offline test metrics are documented separately and do not determine a production winner."
        stamp="CLASSIFICATION / 27 INTENTS"
      />

      <div className={styles.callout} role="note">
        <div>
          <strong>No production model winner has been selected.</strong>
          <p>
            Both providers remain selectable in the Workbench. Offline held-out metrics do not change that selection
            state. Scores are uncalibrated ranking probabilities, not calibrated confidence.
          </p>
        </div>
      </div>

      <ModelLabRuntime />

      <section className={styles.section}>
        <SectionHeading
          index="02 / MODEL DESIGNS"
          title="What is running?"
          id="model-design-title"
          description="Training and architecture facts from the model cards; these are repository-documented facts, not values returned by the runtime status API."
        />
        <div className={styles.modelGrid}>
          <article className={styles.modelCard}>
            <span className={styles.sectionIndex}>MODEL A / BASELINE</span>
            <h3>TF-IDF + Logistic Regression</h3>
            <p>
              A word unigram classifier trained for 27-class intent classification. The current free runtime
              implementation uses a NumPy CPU predictor.
            </p>
            <dl className={styles.specList}>
              <div><dt>Word n-gram range</dt><dd>[1, 1]</dd></div>
              <div><dt>Regularization</dt><dd>C = 2.0</dd></div>
              <div><dt>Maximum vocabulary</dt><dd>100,000 features</dd></div>
              <div><dt>Solver</dt><dd>lbfgs</dd></div>
              <div><dt>Maximum iterations</dt><dd>2,500</dd></div>
              <div><dt>Class weighting</dt><dd>None</dd></div>
            </dl>
            <SourceNote>docs/ml/TFIDF_BASELINE_MODEL_CARD.md; backend/app/services/model_registry_free.py</SourceNote>
          </article>

          <article className={styles.modelCard}>
            <span className={styles.sectionIndex}>MODEL B / CONTEXTUAL</span>
            <h3>Fine-tuned DistilBERT</h3>
            <p>
              A 27-class sequence classifier. The checked-in free runtime uses dynamic INT8 ONNX Runtime on CPU,
              not a PyTorch/Transformers serving path.
            </p>
            <dl className={styles.specList}>
              <div><dt>Base checkpoint</dt><dd>distilbert/distilbert-base-uncased</dd></div>
              <div><dt>Sequence classifier</dt><dd>27 classes</dd></div>
              <div><dt>Training max length</dt><dd>128 tokens</dd></div>
              <div><dt>Selected epochs / batch</dt><dd>3 / 4</dd></div>
              <div><dt>Learning rate</dt><dd>2e-5</dd></div>
              <div><dt>Weight decay</dt><dd>0.01</dd></div>
              <div><dt>Optimizer</dt><dd>AdamW</dd></div>
              <div><dt>Scheduler</dt><dd>Linear decay with warmup</dd></div>
            </dl>
            <SourceNote>docs/ml/DISTILBERT_MODEL_CARD.md; backend/app/services/model_registry_free.py</SourceNote>
          </article>
        </div>
      </section>

      <section className={styles.section} aria-labelledby="score-meaning-title">
        <SectionHeading
          index="03 / SCORE SEMANTICS"
          title="A ranking signal, not confidence"
          id="score-meaning-title"
        />
        <p className={styles.prose}>
          The returned prediction scores are uncalibrated probabilities used to rank candidate intents. No confidence
          calibration has been evaluated, so a high score must not be interpreted as a calibrated probability that a
          prediction is correct.
        </p>
      </section>

      <Link className={styles.actionLink} href="/">
        Compare providers on a ticket in the Workbench <ArrowRight size={15} aria-hidden="true" />
      </Link>
    </>
  );
}

function formatMetric(value: number, kind: "percentage" | "count"): string {
  return kind === "percentage" ? `${(value * 100).toFixed(4)}%` : value.toLocaleString("en-US");
}

export function EvaluationPage() {
  return (
    <>
      <PageIntro
        kicker="02 / EVALUATION"
        title="Evidence from one"
        emphasis="held-out split."
        description="The figures below are a committed offline evaluation snapshot on Bitext synthetic/hybrid data. They are not production or real-world performance claims."
        stamp="OFFLINE SNAPSHOT / 2,428 TEST ROWS"
      />

      <section className={styles.section} aria-labelledby="test-metrics-title">
        <SectionHeading
          index="01 / HELD-OUT TEST"
          title="Intent-classification metrics"
          id="test-metrics-title"
          description="Each model was evaluated on the same 2,428-row test split across 27 intent classes."
        />
        <div
          className={styles.tableFrame}
          role="region"
          aria-label="Held-out test metrics table; scroll horizontally if needed"
          tabIndex={0}
        >
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Metric</th>
                <th scope="col">TF-IDF + Logistic Regression</th>
                <th scope="col">DistilBERT</th>
              </tr>
            </thead>
            <tbody>
              {evaluationMetrics.map((row) => (
                <tr key={row.label}>
                  <th scope="row">{row.label}</th>
                  <td>{formatMetric(row.tfidf, row.kind)}</td>
                  <td>{formatMetric(row.distilbert, row.kind)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <SourceNote>
          Offline snapshot from reports/model_comparison/comparative_metrics.json and model cards; not live API metrics.
        </SourceNote>
      </section>

      <section className={styles.section} aria-labelledby="paired-title">
        <SectionHeading
          index="02 / PAIRED COMPARISON"
          title="Difference on this test split"
          id="paired-title"
          description="Paired analyses compare aligned test examples. Their interval is not a guarantee of generalization to production traffic."
        />
        <div className={styles.statGrid}>
          <div className={styles.stat}>
            <strong>{pairedEvaluation.mcnemarPValue.toFixed(6)}</strong>
            <span>McNemar exact two-sided p-value</span>
          </div>
          <div className={styles.stat}>
            <strong>{pairedEvaluation.bootstrapIterations.toLocaleString("en-US")}</strong>
            <span>Paired bootstrap iterations</span>
          </div>
          <div className={styles.stat}>
            <strong>+0.3707 to +1.0708 percentage points</strong>
            <span>Accuracy delta 95% CI · DistilBERT minus TF-IDF</span>
          </div>
          <div className={styles.stat}>
            <strong>+0.4191 to +1.1739 percentage points</strong>
            <span>Macro F1 delta 95% CI · DistilBERT minus TF-IDF</span>
          </div>
          <div className={styles.stat}>
            <strong>partial_review_user_accepted</strong>
            <span>Model-selection status · human review required</span>
          </div>
          <div className={styles.stat}>
            <strong>null</strong>
            <span>production_model_selected</span>
          </div>
        </div>
      </section>

      <section className={styles.section} aria-labelledby="benchmark-title">
        <SectionHeading
          index="03 / OPTIONAL LOCAL BENCHMARK"
          title="Single-request timings"
          id="benchmark-title"
          description="Local, single-process benchmark measurements only. These are not API, Render, concurrent-load, or production latency."
        />
        <div
          className={styles.tableFrame}
          role="region"
          aria-label="Local benchmark table; scroll horizontally if needed"
          tabIndex={0}
        >
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Model / device</th>
                <th scope="col">Single-request p50</th>
                <th scope="col">Single-request p95</th>
              </tr>
            </thead>
            <tbody>
              {localBenchmarks.map((row) => (
                <tr key={`${row.model}-${row.device}`}>
                  <th scope="row">{row.model} · {row.device}</th>
                  <td>{row.p50Ms.toFixed(6)} ms</td>
                  <td>{row.p95Ms.toFixed(6)} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className={styles.muted}>
          Benchmark metadata: Windows 11; 512 sampled test rows; 10 warmups; 100 repeated single requests. Timings
          include tokenisation and model inference.
        </p>
        <SourceNote>reports/model_comparison/benchmark_metadata.json and docs/ml/MODEL_SELECTION_REPORT.md</SourceNote>
      </section>

      <section className={styles.section} aria-labelledby="review-state-title">
        <SectionHeading
          index="04 / REVIEW STATE"
          title="The audit is still incomplete"
          id="review-state-title"
          description="These are review-process facts, not confirmed leakage findings."
        />
        <div className={styles.statGrid}>
          <div className={styles.stat}><strong>40</strong><span>Assistant-assisted preliminary classifications accepted for review</span></div>
          <div className={styles.stat}><strong>260 / 300</strong><span>Priority-sample records remain unreviewed</span></div>
          <div className={styles.stat}><strong>Not performed</strong><span>Independent domain-expert validation</span></div>
        </div>
      </section>

      <section className={styles.section} aria-labelledby="evaluation-caveats-title">
        <SectionHeading index="05 / READ WITH CARE" title="Evaluation caveats" id="evaluation-caveats-title" />
        <div className={styles.callout} role="note">
          <ul className={styles.list}>
            <li>The Bitext source is publisher-described synthetic/hybrid data, not verified production-ticket history.</li>
            <li>Near-duplicate screening generated candidates; similarity candidates are not proof of leakage.</li>
            <li>Manual similarity review is partial and assistant-assisted; independent domain-expert validation was not performed.</li>
            <li>Confidence calibration was not evaluated.</li>
            <li>No production model winner has been selected.</li>
          </ul>
        </div>
        <SourceNote>{evaluationSources.join(" · ")}</SourceNote>
      </section>
    </>
  );
}

export function MethodologyPage() {
  return (
    <>
      <PageIntro
        kicker="03 / METHODOLOGY"
        title="A pipeline with"
        emphasis="clear boundaries."
        description="SupportIQ combines selectable intent classifiers with deterministic extraction and manually authored business policy. Each layer has a distinct role and explicit limits."
        stamp="ENGLISH / SINGLE-TICKET ANALYSIS"
      />

      <section className={styles.section}>
        <SectionHeading index="01 / AIM & SCOPE" title="A single message, made reviewable" />
        <p className={styles.prose}>
          The initial scope is English-language, single-ticket analysis for customer-support agents and analysts.
          Ticket history, authentication, CRM integrations and multilingual production support are outside the
          current scope.
        </p>
      </section>

      <section className={styles.section}>
        <SectionHeading index="02 / DATASET" title="Bitext synthetic/hybrid support messages" />
        <div className={styles.statGrid}>
          <div className={styles.stat}><strong>26,872</strong><span>Raw rows</span></div>
          <div className={styles.stat}><strong>5</strong><span>Source fields</span></div>
          <div className={styles.stat}><strong>27</strong><span>Intent labels</span></div>
          <div className={styles.stat}><strong>11</strong><span>Observed source categories</span></div>
        </div>
        <p className={styles.prose}>
          The publisher describes the dataset as hybrid synthetic data. It is not verified production-ticket history.
          The classifier input is the instruction text and its target is the intent label; category, flags and
          response remain metadata rather than classifier features.
        </p>
        <SourceNote>docs/data/DATASET_CARD.md; docs/data/DATA_QUALITY_REPORT.md</SourceNote>
      </section>

      <section className={styles.section}>
        <SectionHeading index="03 / PREPARATION" title="Exact duplicates handled before splitting" />
        <ol className={styles.steps}>
          <li><div><strong>Normalize for duplicate detection</strong><span>Unicode NFKC, casefolding, whitespace collapse; punctuation is preserved. Original instruction text remains in prepared rows.</span></div></li>
          <li><div><strong>Quarantine later exact duplicates</strong><span>2,598 later duplicate rows were quarantined, leaving 24,274 prepared rows.</span></div></li>
          <li><div><strong>Stratify by intent</strong><span>80/10/10 train, validation and test split with seed 42. Every intent appears in all three splits.</span></div></li>
        </ol>
        <div className={styles.tableFrame} role="region" aria-label="Prepared split counts" tabIndex={0}>
          <table className={styles.table}>
            <thead><tr><th scope="col">Split</th><th scope="col">Rows</th><th scope="col">Intent classes</th></tr></thead>
            <tbody>
              <tr><th scope="row">Train</th><td>19,418</td><td>27</td></tr>
              <tr><th scope="row">Validation</th><td>2,428</td><td>27</td></tr>
              <tr><th scope="row">Test</th><td>2,428</td><td>27</td></tr>
              <tr><th scope="row">Total</th><td>24,274</td><td>27</td></tr>
            </tbody>
          </table>
        </div>
        <p className={styles.muted}>Exact normalized cross-split overlap: zero. This does not establish that semantic near-duplicates are absent.</p>
        <SourceNote>docs/data/DATA_PREPARATION.md; docs/data/DATA_QUALITY_REPORT.md</SourceNote>
      </section>

      <section className={styles.section}>
        <SectionHeading index="04 / CLASSIFIERS" title="Two intent models remain selectable" />
        <div className={styles.modelGrid}>
          <article className={styles.modelCard}>
            <h3>Model A · TF-IDF + Logistic Regression</h3>
            <p>Word unigram [1, 1]; C=2.0; maximum vocabulary 100,000; lbfgs; 2,500 iterations; no class weighting.</p>
            <SourceNote>docs/ml/TFIDF_BASELINE_MODEL_CARD.md</SourceNote>
          </article>
          <article className={styles.modelCard}>
            <h3>Model B · Fine-tuned DistilBERT</h3>
            <p>Checkpoint distilbert/distilbert-base-uncased; 27 classes; max length 128; 3 selected epochs; batch 4; learning rate 2e-5; weight decay 0.01; AdamW; linear decay with warmup.</p>
            <SourceNote>docs/ml/DISTILBERT_MODEL_CARD.md</SourceNote>
          </article>
        </div>
      </section>

      <section className={styles.section}>
        <SectionHeading index="05 / INFORMATION EXTRACTION" title="Deterministic rules, not trained NER" />
        <p className={styles.prose}>
          Regex and alias rules identify business objects, labelled identifiers, currency amounts, explicit dates and
          configured signal codes. Matches preserve the source text and offsets. The extractor is deterministic; it
          does not use a custom trained NER model.
        </p>
        <p className={styles.muted}>
          Signal matching is lexical evidence. Bounded rules separately mark some signals active, negated or resolved;
          those heuristics do not provide full natural-language understanding.
        </p>
        <SourceNote>docs/ml/PHASE_11_INFORMATION_EXTRACTION.md; backend/app/services/extraction_service.py</SourceNote>
      </section>

      <section className={styles.section}>
        <SectionHeading index="06 / DECISION PIPELINE" title="Classifier evidence meets a versioned policy" />
        <ol className={styles.steps}>
          <li><div><strong>Classify</strong><span>The selected provider(s) produce base intent predictions and uncalibrated ranking scores.</span></div></li>
          <li><div><strong>Refine conservatively</strong><span>Configured signals may suggest a refinement only when the target intent is present in model top-k candidates.</span></div></li>
          <li><div><strong>Map category</strong><span>A manual 27-intent-to-11-category mapping supplies SupportIQ taxonomy categories; this is not a category model trained from ground-truth categories.</span></div></li>
          <li><div><strong>Assess signals and priority</strong><span>Versioned business rules choose a P1–P4 policy output and return the rule and evidence.</span></div></li>
          <li><div><strong>Flag for human review</strong><span>Review triggers include model disagreement, unresolved intent, margin below 0.05, unsupported or multiple refinement targets, unmapped intent and an active P1 security signal.</span></div></li>
        </ol>
        <div className={styles.priorityList} aria-label="Priority policy examples">
          <div className={styles.priorityRow}><strong>P1</strong><span>Active UNAUTHORIZED_ACCESS — possible account-security event; human verification required.</span></div>
          <div className={styles.priorityRow}><strong>P2</strong><span>Active duplicate charge, payment pending, refund pending, delivery delay or account-access issue.</span></div>
          <div className={styles.priorityRow}><strong>P3</strong><span>Routine default when no higher-priority configured rule applies.</span></div>
          <div className={styles.priorityRow}><strong>P4</strong><span>Configured informational intents when no higher-priority signal applies.</span></div>
        </div>
        <p className={styles.muted}>
          Policy version: business-policy-v1.0.0 · Taxonomy version: support-categories-v1.0.0. These are policy
          outputs, not model predictions or automatic actions.
        </p>
        <SourceNote>backend/app/services/decision_service.py; docs/ml/PHASE_12_BUSINESS_INTELLIGENCE.md</SourceNote>
      </section>

      <section className={styles.section}>
        <SectionHeading index="07 / ARCHITECTURE" title="Request path" />
        <p className={styles.prose}>
          Browser → Next.js → FastAPI → inference provider(s) + deterministic extraction → business policy → structured
          JSON → Workbench UI.
        </p>
        <SourceNote>docs/architecture/SYSTEM_ARCHITECTURE.md; docs/backend/PHASE_13_FASTAPI_BACKEND.md</SourceNote>
      </section>

      <section className={styles.section}>
        <SectionHeading index="08 / LIMITATIONS" title="What this system does not establish" />
        <ul className={styles.list}>
          <li>Synthetic/hybrid dataset results do not establish production performance.</li>
          <li>Similarity screening and manual review are incomplete; no independent domain-expert validation was performed.</li>
          <li>Prediction scores are uncalibrated ranking probabilities.</li>
          <li>Negation and resolution handling use limited lexical heuristics.</li>
          <li>Category and priority policy requires domain validation; no real customer action is executed.</li>
          <li>No production model winner has been selected.</li>
        </ul>
      </section>
    </>
  );
}

export function HelpPage() {
  return (
    <>
      <PageIntro
        kicker="04 / HELP & EXAMPLES"
        title="A careful first"
        emphasis="analysis."
        description="Use the Workbench to compare model evidence and understand deterministic policy results. Treat every output as decision support for a person, not an instruction to act."
        stamp="QUICK GUIDE / HUMAN REVIEW"
      />

      <section className={styles.section}>
        <SectionHeading index="01 / USING THE WORKBENCH" title="Prepare one message" />
        <div className={styles.helpItem}>
          <h3>Where should I paste the message?</h3>
          <p>
            Paste the customer&apos;s original words into the Customer message field. The form accepts 12–5,000
            characters: the 12-character minimum is measured after trimming surrounding whitespace, and the input is
            capped at 5,000 characters.
          </p>
        </div>
        <div className={styles.helpItem}>
          <h3>Which analysis mode should I choose?</h3>
          <p>
            Traditional ML selects TF-IDF + Logistic Regression. Contextual model selects fine-tuned DistilBERT.
            Compare both requests both providers together so you can inspect agreement or disagreement. No production
            winner has been selected.
          </p>
        </div>
      </section>

      <section className={styles.section}>
        <SectionHeading index="02 / READING A RESULT" title="Evidence first, then policy" />
        <div className={styles.twoColumn}>
          <div className={styles.contentCard}>
            <div className={styles.helpItem}>
              <h3>Model predictions and scores</h3>
              <p>Each selected model returns its predicted intent, ranking score, top candidates, device and runtime metadata. Scores are uncalibrated ranking probabilities, not calibrated confidence.</p>
            </div>
            <div className={styles.helpItem}>
              <h3>Base and final intent</h3>
              <p>The base intent is the classifier result. A final intent may reflect a bounded, signal-supported refinement; the source explanation describes whether that rule applied.</p>
            </div>
            <div className={styles.helpItem}>
              <h3>Category and priority</h3>
              <p>The category comes from a manually authored SupportIQ mapping. P1–P4 are manually authored policy outputs with a rule identifier and explanation, not model predictions or automatic actions.</p>
            </div>
          </div>
          <div className={styles.contentCard}>
            <div className={styles.helpItem}>
              <h3>Extraction spans</h3>
              <p>Business objects, labelled identifiers, amounts, dates and configured signals include source text and spans so a reviewer can check what matched.</p>
            </div>
            <div className={styles.helpItem}>
              <h3>Active, negated and resolved</h3>
              <p>These are statuses assigned by limited lexical context rules. Inspect the original message because complex negation, resolution, sarcasm or mixed clauses may be missed.</p>
            </div>
            <div className={styles.helpItem}>
              <h3>Reasons and needs_review</h3>
              <p>Review reasons explain which configured checks fired. A model disagreement or needs_review=true requires human inspection before relying on the result.</p>
            </div>
          </div>
        </div>
      </section>

      <section className={styles.section}>
        <SectionHeading
          index="03 / ILLUSTRATIVE EXAMPLES"
          title="Start with a sample message"
          description="These four examples are shared with the Workbench to keep the wording consistent."
        />
        <div className={styles.exampleList}>
          {sampleTickets.map((sample) => (
            <article className={styles.example} key={sample.id}>
              <div className={styles.exampleHead}>
                <strong>{sample.label}</strong>
                <span>{sample.category}</span>
              </div>
              <blockquote>“{sample.text}”</blockquote>
            </article>
          ))}
        </div>
        <p className={styles.muted}>
          These are frontend illustrative examples, not certified dataset samples or curated API examples. The API
          examples endpoint currently reports pending curated examples and returns an empty list.
        </p>
      </section>

      <section className={styles.section}>
        <SectionHeading index="04 / DATA HANDLING" title="Submit only what is needed" />
        <div className={styles.privacyWarning} role="note">
          <h3>Customer-data caution</h3>
          <p>
            The message is submitted to the configured API only when you click Request analysis. Do not enter
            passwords, payment-card or bank details, or sensitive customer personal information.
          </p>
          <ul>
            <li>The public demo has no authentication or durable rate limiting.</li>
            <li>There is no database or ticket persistence.</li>
            <li>Use the minimum text needed for the analysis.</li>
          </ul>
        </div>
      </section>

      <Link className={styles.actionLink} href="/">
        Open the Ticket Workbench <ArrowRight size={15} aria-hidden="true" />
      </Link>
    </>
  );
}
