import type { BusinessDecisionResponse } from "../../lib/supportiq-api";
import styles from "./business-decision-results.module.css";

type Props = {
  result: BusinessDecisionResponse;
};

function humanize(value: string | null | undefined): string {
  if (!value) return "Not resolved";
  return value
    .replace(/_/g, " ")
    .toLowerCase()
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function modelName(modelId: string): string {
  if (modelId === "tfidf") return "TF-IDF + Logistic Regression";
  if (modelId === "distilbert") return "Fine-tuned DistilBERT";
  return humanize(modelId);
}

function formatSpan(start: number, end: number): string {
  return `Characters ${start}–${end}`;
}

export default function BusinessDecisionResults({ result }: Props) {
  const modelEntries = Object.entries(result.model_results);
  const statusLabel = result.needs_review
    ? "Human review required"
    : result.decision_status === "classified"
      ? "Classified"
      : "Unresolved";

  return (
    <section
      className={styles.panel}
      aria-labelledby="business-decision-title"
      aria-live="polite"
    >
      <header className={styles.header}>
        <div>
          <span className={styles.eyebrow}>LIVE BUSINESS INTELLIGENCE</span>
          <h2 id="business-decision-title">Support decision</h2>
          <p>Classifier output, extracted evidence and versioned policy in one view.</p>
        </div>
        <span
          className={`${styles.status} ${result.needs_review ? styles.statusReview : styles.statusReady}`}
          role="status"
        >
          {statusLabel}
        </span>
      </header>

      <div className={styles.summaryGrid}>
        <article className={styles.summaryCard}>
          <span className={styles.summaryLabel}>FINAL INTENT</span>
          <strong className={styles.intentValue}>{humanize(result.final_intent)}</strong>
          <small>Base: {humanize(result.base_intent)}</small>
        </article>
        <article className={styles.summaryCard}>
          <span className={styles.summaryLabel}>ISSUE CATEGORY</span>
          <strong>{result.issue_category ?? "Unmapped"}</strong>
          <small>{result.refinement_rule_id ?? "No refinement rule applied"}</small>
        </article>
        <article className={`${styles.summaryCard} ${styles.priorityCard}`}>
          <span className={styles.summaryLabel}>POLICY PRIORITY</span>
          <strong className={`${styles.priorityValue} ${styles[`priority${result.priority}`]}`}>
            {result.priority}
          </strong>
          <small>{result.priority_rule_id}</small>
        </article>
      </div>

      <div className={styles.decisionMeta}>
        <span>Model agreement: <strong>{humanize(result.model_agreement)}</strong></span>
        <span>Selected source: <strong>{humanize(result.selected_model)}</strong></span>
        <span>Decision: <strong>{humanize(result.decision_status)}</strong></span>
      </div>

      <section className={styles.section} aria-labelledby="model-evidence-title">
        <div className={styles.sectionHeader}>
          <div>
            <span className={styles.sectionEyebrow}>01 / CLASSIFICATION</span>
            <h3 id="model-evidence-title">Model evidence</h3>
          </div>
          <span className={styles.count}>{modelEntries.length} provider(s)</span>
        </div>
        <div className={styles.modelGrid}>
          {modelEntries.map(([modelId, prediction]) => {
            if (!prediction) return null;
            return (
              <article className={styles.modelCard} key={modelId}>
                <div className={styles.modelHeader}>
                  <strong>{modelName(modelId)}</strong>
                  <span>{prediction.device.toUpperCase()}</span>
                </div>
                <div className={styles.predictedLabel}>TOP INTENT</div>
                <div className={styles.predictedIntent}>{humanize(prediction.intent)}</div>
                <div className={styles.predictionMeta}>
                  <span>Score</span>
                  <strong>
                    {prediction.score === null
                      ? "Not available"
                      : `${(prediction.score * 100).toFixed(2)}%`}
                  </strong>
                </div>
                <div className={styles.topKList}>
                  {prediction.top_k.slice(0, 5).map((item, index) => (
                    <div className={styles.topKRow} key={`${item.intent}-${index}`}>
                      <span>{index + 1}. {humanize(item.intent)}</span>
                      <span>{(item.score * 100).toFixed(2)}%</span>
                    </div>
                  ))}
                </div>
                <div className={styles.modelFoot}>
                  <span>{prediction.latency_ms.toFixed(2)} ms</span>
                  <span title={prediction.model_version}>{prediction.model_version}</span>
                </div>
                <p className={styles.disclaimer}>
                  Model scores are uncalibrated probabilities for ranking, not calibrated confidence.
                </p>
              </article>
            );
          })}
        </div>
        <p className={styles.explanation}>{result.refinement_explanation}</p>
      </section>

      <section className={styles.section} aria-labelledby="extraction-title">
        <div className={styles.sectionHeader}>
          <div>
            <span className={styles.sectionEyebrow}>02 / INFORMATION EXTRACTION</span>
            <h3 id="extraction-title">Structured evidence</h3>
          </div>
          <span className={styles.count}>
            {result.extraction.counts.business_objects +
              result.extraction.counts.structured_slots +
              result.extraction.counts.signals} matches
          </span>
        </div>

        <div className={styles.countGrid}>
          <div><strong>{result.extraction.counts.business_objects}</strong><span>Business objects</span></div>
          <div><strong>{result.extraction.counts.structured_slots}</strong><span>Structured slots</span></div>
          <div><strong>{result.extraction.counts.signals}</strong><span>Lexical signals</span></div>
        </div>

        <div className={styles.evidenceGroup}>
          <h4>Business objects</h4>
          {result.extraction.business_objects.length ? (
            <div className={styles.evidenceList}>
              {result.extraction.business_objects.map((item, index) => (
                <div className={styles.evidenceItem} key={`${item.start}-${item.end}-${index}`}>
                  <span className={styles.evidenceType}>{humanize(item.canonical_value)}</span>
                  <strong>{item.matched_text}</strong>
                  <small>{formatSpan(item.start, item.end)}</small>
                </div>
              ))}
            </div>
          ) : <p className={styles.empty}>No business objects detected.</p>}
        </div>

        <div className={styles.evidenceGroup}>
          <h4>Structured slots</h4>
          {result.extraction.slots.length ? (
            <div className={styles.evidenceList}>
              {result.extraction.slots.map((item, index) => (
                <div className={styles.evidenceItem} key={`${item.start}-${item.end}-${index}`}>
                  <span className={styles.evidenceType}>{humanize(item.slot_type)}</span>
                  <strong>{item.text}</strong>
                  <small>{item.normalized_value} · {formatSpan(item.start, item.end)}</small>
                </div>
              ))}
            </div>
          ) : <p className={styles.empty}>No structured slots detected.</p>}
        </div>

        <div className={styles.evidenceGroup}>
          <h4>Signal assessments</h4>
          {result.signal_assessments.length ? (
            <div className={styles.evidenceList}>
              {result.signal_assessments.map((item, index) => (
                <div className={styles.evidenceItem} key={`${item.start}-${item.end}-${index}`}>
                  <span className={`${styles.signalStatus} ${styles[`signal${item.status}`]}`}>
                    {item.status}
                  </span>
                  <strong>{item.matched_text} · {humanize(item.signal_code)}</strong>
                  <small>{item.status_reason} {formatSpan(item.start, item.end)}</small>
                </div>
              ))}
            </div>
          ) : <p className={styles.empty}>No configured lexical signals detected.</p>}
        </div>
        <p className={styles.offsetNote}>
          Span offsets use Unicode code points and refer to the exact submitted message.
        </p>
      </section>

      <section className={styles.section} aria-labelledby="policy-title">
        <div className={styles.sectionHeader}>
          <div>
            <span className={styles.sectionEyebrow}>03 / EXPLAINABLE POLICY</span>
            <h3 id="policy-title">Why this decision?</h3>
          </div>
          <span className={styles.count}>{result.decision_reasons.length} reason(s)</span>
        </div>
        <p className={styles.explanation}>{result.priority_explanation}</p>
        <p className={styles.marginNote}>
          {result.ranking_margin === null
            ? "Ranking margin unavailable. "
            : `Selected ranking margin: ${(result.ranking_margin * 100).toFixed(2)}%. `}
          {result.ranking_margin_semantics}
        </p>
        {result.priority_evidence.length ? (
          <div className={styles.priorityEvidence}>
            <strong>Priority evidence</strong>
            {result.priority_evidence.map((item, index) => (
              <span key={`${item.signal_code}-${index}`}>
                {humanize(item.signal_code)} · {item.status}
              </span>
            ))}
          </div>
        ) : null}
        <div className={styles.reasonList}>
          {result.decision_reasons.map((reason, index) => (
            <div className={styles.reasonItem} key={`${reason.code}-${index}`}>
              <span>{reason.code}</span>
              <p>{reason.message}</p>
            </div>
          ))}
        </div>
        {result.needs_review_reasons.length ? (
          <div className={styles.reviewBox}>
            <strong>Human review flags</strong>
            <ul>
              {result.needs_review_reasons.map((reason) => <li key={reason}>{humanize(reason)}</li>)}
            </ul>
          </div>
        ) : (
          <p className={styles.noReview}>No configured needs-review rule was triggered for this result.</p>
        )}
      </section>

      <footer className={styles.footer}>
        <span>REQUEST {result.request_id}</span>
        <span>POLICY {result.policy_version} · TAXONOMY {result.taxonomy_version}</span>
        <p>{result.note}</p>
        <p>Policy categories and priorities are manually authored rules. They do not execute customer, account or payment actions.</p>
      </footer>
    </section>
  );
}
