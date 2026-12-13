"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronRight,
  CircleHelp,
  Clock3,
  Gauge,
  Inbox,
  Layers3,
  LockKeyhole,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  Activity,
} from "lucide-react";
import styles from "./workbench.module.css";
import SignalPrismPanel from "../three/signal-prism-panel";
import {
  getModelInfo,
  getReadiness,
  requestAnalysis,
  SupportIQApiError,
} from "../../lib/supportiq-api";
import type { AnalysisResponse } from "../../lib/supportiq-api";

type ModelMode = "tfidf" | "distilbert" | "both";
type Feedback = {
  kind: "error" | "unavailable" | "success";
  message: string;
  code?: string;
  requestId?: string;
} | null;

type ApiStatus = "checking" | "connected" | "offline";

type SampleTicket = {
  id: string;
  label: string;
  category: string;
  text: string;
};

const MAX_MESSAGE_LENGTH = 5000;
const MIN_MESSAGE_LENGTH = 12;

const sampleTickets: SampleTicket[] = [
  {
    id: "billing",
    label: "Duplicate payment",
    category: "BILLING",
    text: "I was charged twice for the same order, and one of the payments is still showing as pending.",
  },
  {
    id: "refund",
    label: "Refund delay",
    category: "REFUND",
    text: "My refund was approved last week, but I still have not received the amount in my bank account.",
  },
  {
    id: "delivery",
    label: "Missing delivery",
    category: "DELIVERY",
    text: "My order says delivered, but nothing has arrived at my address. Can you help me check it?",
  },
  {
    id: "account",
    label: "Login problem",
    category: "ACCOUNT",
    text: "I cannot sign in to my account even after resetting my password twice.",
  },
];

const modelOptions: {
  value: ModelMode;
  eyebrow: string;
  title: string;
  description: string;
  shortName: string;
}[] = [
  {
    value: "tfidf",
    eyebrow: "BASELINE",
    title: "Traditional ML",
    description: "TF-IDF with Logistic Regression.",
    shortName: "TF-IDF + LR",
  },
  {
    value: "distilbert",
    eyebrow: "TRANSFORMER",
    title: "Contextual model",
    description: "Fine-tuned DistilBERT encoder.",
    shortName: "DistilBERT",
  },
  {
    value: "both",
    eyebrow: "SIDE BY SIDE",
    title: "Compare both",
    description: "Review both model predictions together.",
    shortName: "A / B comparison",
  },
];

function BrandMark() {
  return (
    <svg
      className={styles.brandMark}
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M20 3.5 35 12v16L20 36.5 5 28V12L20 3.5Z"
        stroke="currentColor"
        strokeWidth="1.25"
      />
      <path
        d="m20 9 9.5 5.5v11L20 31l-9.5-5.5v-11L20 9Z"
        fill="#C9F36B"
        stroke="currentColor"
        strokeWidth="1.1"
      />
      <path
        d="M20 9v22m9.5-16.5L20 20l-9.5-5.5"
        stroke="#526B35"
        strokeWidth="1.1"
      />
    </svg>
  );
}

function SidebarItem({
  icon: Icon,
  label,
  active = false,
  soon = false,
}: {
  icon: typeof Inbox;
  label: string;
  active?: boolean;
  soon?: boolean;
}) {
  if (active) {
    return (
      <Link
        href="/"
        className={`${styles.navItem} ${styles.navItemActive}`}
        aria-current="page"
      >
        <Icon size={17} strokeWidth={1.8} />
        <span>{label}</span>
        <span className={styles.navActiveMark} aria-hidden="true" />
      </Link>
    );
  }

  return (
    <div
      className={`${styles.navItem} ${styles.navItemDisabled}`}
      aria-disabled="true"
      title={`${label} will be available in a later development phase`}
    >
      <Icon size={17} strokeWidth={1.8} />
      <span>{label}</span>
      {soon ? <span className={styles.soonTag}>LATER</span> : null}
    </div>
  );
}

export default function Workbench() {
  const [message, setMessage] = useState("");
  const [modelMode, setModelMode] = useState<ModelMode>("both");
  const [feedback, setFeedback] = useState<Feedback>(null);
  const [selectedSample, setSelectedSample] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [apiStatus, setApiStatus] = useState<ApiStatus>("checking");
  const [inferenceAvailable, setInferenceAvailable] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResponse | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let isMounted = true;

    async function checkApiStatus() {
      try {
        const [readiness, modelInfo] = await Promise.all([
          getReadiness(controller.signal),
          getModelInfo(controller.signal),
        ]);

        if (!isMounted) return;

        const isReady = readiness.status === "ready";

        setApiStatus(isReady ? "connected" : "offline");
        setInferenceAvailable(
          isReady &&
            readiness.capabilities.analysis &&
            modelInfo.inference_enabled,
        );
      } catch {
        if (!isMounted) return;

        setApiStatus("offline");
        setInferenceAvailable(false);
      }
    }

    void checkApiStatus();

    return () => {
      isMounted = false;
      controller.abort();
    };
  }, []);

  const selectedModel = modelOptions.find((option) => option.value === modelMode);

  const apiStatusLabel =
    apiStatus === "checking"
      ? "CHECKING API"
      : apiStatus === "connected"
        ? "API CONNECTED"
        : "API OFFLINE";

  const inferenceStatusLabel =
    apiStatus === "checking"
      ? "checking model availability"
      : apiStatus === "offline"
        ? "model status unavailable"
        : inferenceAvailable
          ? "inference ready"
          : "models not registered";
  const messageLength = message.length;
  const remainingCharacters = MAX_MESSAGE_LENGTH - messageLength;

  function handleSampleSelect(sample: SampleTicket) {
    setMessage(sample.text);
    setSelectedSample(sample.id);
    setFeedback(null);
    setAnalysisResult(null);
  }

  function handleMessageChange(value: string) {
    setMessage(value);
    setSelectedSample(null);
    setFeedback(null);
    setAnalysisResult(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (isSubmitting) return;

    const normalizedMessage = message.trim();

    if (normalizedMessage.length < MIN_MESSAGE_LENGTH) {
      setFeedback({
        kind: "error",
        message: `Enter at least ${MIN_MESSAGE_LENGTH} characters before requesting analysis.`,
      });
      return;
    }

    if (normalizedMessage.length > MAX_MESSAGE_LENGTH) {
      setFeedback({
        kind: "error",
        message: `Keep the message within ${MAX_MESSAGE_LENGTH.toLocaleString()} characters.`,
      });
      return;
    }

    setIsSubmitting(true);
    setFeedback(null);

    try {
      const result = await requestAnalysis({
        text: normalizedMessage,
        model: modelMode,
      });

      setAnalysisResult(result);
      setApiStatus("connected");
      setInferenceAvailable(true);
      setFeedback({
        kind: "success",
        message: "Intent classification completed. Review the model output below.",
        requestId: result.request_id,
      });
    } catch (error) {
      if (error instanceof SupportIQApiError) {
        setApiStatus("connected");

        if (error.status === 503) {
          setInferenceAvailable(false);
          setFeedback({
            kind: "unavailable",
            message:
              "The API received your request, but the analysis pipeline is not configured. No model ran and no prediction was generated.",
            code: error.code,
            requestId: error.requestId ?? undefined,
          });
        } else {
          setFeedback({
            kind: "error",
            message: `The SupportIQ API returned HTTP ${error.status}: ${error.message}`,
            code: error.code,
            requestId: error.requestId ?? undefined,
          });
        }
      } else {
        setApiStatus("offline");
        setFeedback({
          kind: "error",
          message:
            "Could not reach the SupportIQ API. Confirm that FastAPI is running and check NEXT_PUBLIC_SUPPORTIQ_API_URL.",
        });
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleClear() {
    setMessage("");
    setSelectedSample(null);
    setFeedback(null);
    setAnalysisResult(null);
  }

  return (
    <div className={styles.appFrame}>
      <aside className={styles.sidebar} aria-label="SupportIQ workspace navigation">
        <Link href="/" className={styles.brand} aria-label="SupportIQ home">
          <BrandMark />
          <span className={styles.brandCopy}>
            <span className={styles.brandName}>SupportIQ</span>
            <span className={styles.brandSubtitle}>CUSTOMER SIGNAL INTELLIGENCE</span>
          </span>
        </Link>

        <div className={styles.workspaceSwitcher}>
          <span className={styles.workspaceGlyph}>S</span>
          <span className={styles.workspaceCopy}>
            <span className={styles.workspaceLabel}>WORKSPACE</span>
            <span className={styles.workspaceName}>Support operations</span>
          </span>
          <span className={styles.workspaceChevron} aria-hidden="true">⌄</span>
        </div>

        <nav className={styles.sidebarNav} aria-label="Primary navigation">
          <span className={styles.navSectionLabel}>WORKSPACE</span>
          <SidebarItem icon={Inbox} label="Ticket workbench" active />

          <span className={`${styles.navSectionLabel} ${styles.navSectionSpaced}`}>
            INSIGHTS
          </span>
          <SidebarItem icon={Layers3} label="Model laboratory" soon />
          <SidebarItem icon={Gauge} label="Evaluation" soon />

          <span className={`${styles.navSectionLabel} ${styles.navSectionSpaced}`}>
            RESOURCES
          </span>
          <SidebarItem icon={BookOpen} label="Methodology" soon />
          <SidebarItem icon={CircleHelp} label="Help & examples" soon />
        </nav>

        <div className={styles.sidebarBottom}>
          <div className={styles.sidebarPrivacy}>
            <span className={styles.privacyIcon}><LockKeyhole size={14} /></span>
            <span>
              <strong>API submission</strong>
              <small>Your message is sent only when you request analysis.</small>
            </span>
          </div>
          <Link href="/design-system" className={styles.foundationLink}>
            <span>Design foundation</span>
            <ArrowUpRight size={14} />
          </Link>
          <div className={styles.sidebarVersion}>
            <span>SUPPORTIQ</span>
            <span>WORKSPACE PREVIEW / 0.1</span>
          </div>
        </div>
      </aside>

      <main className={styles.main} id="main-content">
        <header className={styles.topbar}>
          <div className={styles.breadcrumbs}>
            <span>WORKSPACE</span>
            <ChevronRight size={13} />
            <strong>Ticket workbench</strong>
          </div>
          <div className={styles.topbarRight}>
            <span
              className={`${styles.previewPill} ${
                apiStatus === "connected"
                  ? styles.apiStatusOnline
                  : apiStatus === "offline"
                    ? styles.apiStatusOffline
                    : styles.apiStatusChecking
              }`}
              aria-live="polite"
            >
              <span className={styles.previewDot} />
              {apiStatusLabel}
            </span>
            <span className={styles.topbarDivider} />
            <span className={styles.topbarVersion}>
              {inferenceStatusLabel.toUpperCase()}
            </span>
          </div>
        </header>

        <div className={styles.content}>
          <section className={styles.pageIntro} aria-labelledby="page-title">
            <div className={styles.introCopy}>
              <div className={styles.eyebrow}>
                <span className={styles.eyebrowLine} />
                CUSTOMER SUPPORT / NEW ANALYSIS
              </div>
              <h1 id="page-title">
                Start with the customer&apos;s <em>words.</em>
              </h1>
              <p>
                Submit a customer-support message to the versioned API. The workbench reports service and model availability without inventing a prediction.
              </p>
            </div>
            <div className={styles.introAside}>
              <span className={styles.introAsideIndex}>01 / WORKBENCH</span>
              <span className={styles.introAsideText}>A clearer view of every support signal.</span>
            </div>
          </section>

          <div className={styles.workspaceGrid}>
            <section className={styles.inputColumn} aria-label="Ticket preparation">
              <form
                className={styles.ticketPanel}
                onSubmit={handleSubmit}
                noValidate
                aria-busy={isSubmitting}
              >
                <div className={styles.panelHeader}>
                  <div className={styles.panelTitleGroup}>
                    <span className={styles.panelIcon}><MessageSquareText size={17} /></span>
                    <div>
                      <h2>Customer message</h2>
                      <p>Use the customer&apos;s original words. No need to rewrite the complaint.</p>
                    </div>
                  </div>
                  <span className={styles.stepMarker}>STEP 01</span>
                </div>

                <label className={styles.fieldLabel} htmlFor="customer-message">
                  TICKET DESCRIPTION <span>REQUIRED</span>
                </label>
                <textarea
                  id="customer-message"
                  className={styles.messageInput}
                  value={message}
                  onChange={(event) => handleMessageChange(event.target.value)}
                  placeholder="Paste the customer’s message here…\n\nFor example: I was charged twice for the same order, but the transaction is still pending."
                  maxLength={MAX_MESSAGE_LENGTH}
                  rows={7}
                  aria-describedby="message-help message-count"
                />
                <div className={styles.inputMeta}>
                  <span id="message-help" className={styles.inputHint}>
                    Include the problem and any relevant context you have.
                  </span>
                  <span
  id="message-count"
  className={styles.characterCount}
  aria-live="polite"
>
  {messageLength.toLocaleString()} /{" "}
  {MAX_MESSAGE_LENGTH.toLocaleString()}{" "}
  · {remainingCharacters.toLocaleString()} left
</span>
                </div>

                <div className={styles.sampleArea}>
                  <div className={styles.sampleHeading}>
                    <span>NEED A STARTING POINT?</span>
                    <span>SELECT AN EXAMPLE</span>
                  </div>
                  <div className={styles.sampleGrid}>
                    {sampleTickets.map((sample) => (
                      <button
                        key={sample.id}
                        type="button"
                        className={`${styles.sampleButton} ${selectedSample === sample.id ? styles.sampleButtonSelected : ""}`}
                        onClick={() => handleSampleSelect(sample)}
                        aria-pressed={selectedSample === sample.id}
                      >
                        <span className={styles.sampleCategory}>{sample.category}</span>
                        <span className={styles.sampleLabel}>{sample.label}</span>
                        <ArrowUpRight size={14} className={styles.sampleArrow} />
                      </button>
                    ))}
                  </div>
                </div>

                <div className={styles.panelRule} />

                <div className={styles.modelHeader}>
                  <div>
                    <div className={styles.fieldLabel}>ANALYSIS MODE</div>
                    <p>Choose how the message should be reviewed.</p>
                  </div>
                  <span className={styles.stepMarker}>STEP 02</span>
                </div>

                <div className={styles.modelOptions} role="group" aria-label="Select analysis model">
                  {modelOptions.map((option, index) => (
                    <button
                      key={option.value}
                      type="button"
                      className={`${styles.modelOption} ${modelMode === option.value ? styles.modelOptionSelected : ""}`}
                      onClick={() => {
                        setModelMode(option.value);
                        setFeedback(null);
                        setAnalysisResult(null);
                      }}
                      aria-pressed={modelMode === option.value}
                    >
                      <span className={styles.modelOptionTop}>
                        <span className={styles.modelEyebrow}>{option.eyebrow}</span>
                        <span className={styles.modelRadio}>
                          {modelMode === option.value ? <Check size={11} strokeWidth={2.5} /> : null}
                        </span>
                      </span>
                      <strong>{option.title}</strong>
                      <span className={styles.modelDescription}>{option.description}</span>
                      {index === 2 ? <span className={styles.recommendedTag}>RECOMMENDED FOR COMPARISON</span> : null}
                    </button>
                  ))}
                </div>

                <div className={styles.submitRow}>
                  <div className={styles.submitNote}>
                    <ShieldCheck size={15} />
                    <span>The message is sent to the configured API only when submitted.</span>
                  </div>
                  <div className={styles.submitActions}>
                    <button
                      type="button"
                      className={styles.clearButton}
                      onClick={handleClear}
                      disabled={isSubmitting}
                    >
                      Clear
                    </button>
                    <button
                      type="submit"
                      className={styles.submitButton}
                      disabled={isSubmitting}
                    >
                      {isSubmitting ? "Contacting API..." : "Request analysis"}
                      {!isSubmitting ? <ArrowRight size={16} /> : null}
                    </button>
                  </div>
                </div>

                {feedback ? (
                  <div
                    className={`${styles.feedback} ${
                      feedback.kind === "success"
                        ? styles.feedbackPrepared
                        : styles.feedbackError
                    }`}
                    role={feedback.kind === "success" ? "status" : "alert"}
                    aria-live="polite"
                  >
                    <span className={styles.feedbackIcon}>
                      {feedback.kind === "success" ? (
                        <Check size={16} />
                      ) : (
                        <CircleHelp size={16} />
                      )}
                    </span>
                    <span>
                      {feedback.message}
                      {feedback.code || feedback.requestId ? (
                        <small className={styles.feedbackMeta}>
                          {feedback.code ? `CODE: ${feedback.code}` : ""}
                          {feedback.code && feedback.requestId ? " · " : ""}
                          {feedback.requestId ? `REQUEST: ${feedback.requestId}` : ""}
                        </small>
                      ) : null}
                    </span>
                  </div>
                ) : null}
              </form>
              {analysisResult ? (
                <section
                  className={styles.analysisResultPanel}
                  aria-labelledby="analysis-result-title"
                  aria-live="polite"
                >
                  <div className={styles.analysisResultHeader}>
                    <div>
                      <span className={styles.analysisResultEyebrow}>LIVE MODEL OUTPUT</span>
                      <h2 id="analysis-result-title">Intent classification</h2>
                    </div>
                    <span className={styles.analysisResultCount}>
                      {Object.keys(analysisResult.model_results).length} PROVIDER(S)
                    </span>
                  </div>
                  <div className={styles.predictionGrid}>
                    {Object.entries(analysisResult.model_results).map(([modelId, prediction]) => {
                      if (!prediction) return null;
                      const modelLabel =
                        modelId === "tfidf" ? "TF-IDF + Logistic Regression" : "Fine-tuned DistilBERT";
                      return (
                        <article className={styles.predictionCard} key={modelId}>
                          <div className={styles.predictionCardHeader}>
                            <span>{modelLabel}</span>
                            <span className={styles.predictionDevice}>{prediction.device.toUpperCase()}</span>
                          </div>
                          <span className={styles.predictionLabel}>PREDICTED INTENT</span>
                          <strong className={styles.predictedIntent}>
                            {prediction.intent.replace(/_/g, " ")}
                          </strong>
                          <div className={styles.predictionScoreRow}>
                            <span>Top prediction score</span>
                            <strong>
                              {prediction.score === null
                                ? "Not available"
                                : `${(prediction.score * 100).toFixed(2)}%`}
                            </strong>
                          </div>
                          <div className={styles.topKHeading}>RANKED INTENTS</div>
                          <div className={styles.topKList}>
                            {prediction.top_k.map((item, index) => (
                              <div className={styles.topKRow} key={`${item.intent}-${index}`}>
                                <span>{index + 1}. {item.intent.replace(/_/g, " ")}</span>
                                <span>{(item.score * 100).toFixed(2)}%</span>
                              </div>
                            ))}
                          </div>
                          <div className={styles.predictionMeta}>
                            <span>{prediction.latency_ms.toFixed(2)} ms</span>
                            <span title={prediction.model_version}>{prediction.model_version}</span>
                          </div>
                          <p className={styles.scoreDisclaimer}>
                            {prediction.score_semantics === "uncalibrated_probability"
                              ? "Uncalibrated model probability; not calibrated confidence."
                              : "A probability score was not provided by this model."}
                          </p>
                        </article>
                      );
                    })}
                  </div>
                  <p className={styles.analysisScopeNote}>{analysisResult.note}</p>
                  <div className={styles.analysisRequestMeta}>
                    REQUEST ID: {analysisResult.request_id}
                  </div>
                </section>
              ) : null}
              <div className={styles.privacyStrip}>
                <LockKeyhole size={15} />
                <p>
                  <strong>Use care with customer data.</strong> Your message is sent to the configured SupportIQ API only when you submit. Avoid passwords, full payment-card details and other sensitive personal information in this development build.
                </p>
              </div>
            </section>

            <aside className={styles.guideColumn} aria-label="How SupportIQ works">
              <section className={styles.guidePanel}>
                <div className={styles.guidePanelHeader}>
                  <span className={styles.guideKicker}>INTERACTIVE PIPELINE / 3D STUDY</span>
                  <Activity size={18} />
                </div>
                <h2>From message to understanding.</h2>
                <p className={styles.guideIntro}>
                  Explore how customer language becomes a structured support view. Select a stage or a node in the prism to inspect its role.
                </p>

                <SignalPrismPanel />

                <div className={styles.guideFootnote}>
                  <Sparkles size={14} />
                  <span>Evidence first. No hidden priority guess.</span>
                </div>
              </section>

              <section className={styles.outputPanel}>
                <div className={styles.outputPanelTop}>
                  <span className={styles.guideKicker}>WHAT YOU WILL SEE</span>
                  <span className={styles.outputIllustrative}>PLANNED OUTPUT</span>
                </div>
                <div className={styles.outputRow}>
                  <span className={styles.outputIcon}><MessageSquareText size={15} /></span>
                  <span><strong>Issue type</strong><small>What the customer needs help with</small></span>
                  <ArrowUpRight size={14} />
                </div>
                <div className={styles.outputRow}>
                  <span className={styles.outputIcon}><Layers3 size={15} /></span>
                  <span><strong>Relevant details</strong><small>Entities and extracted information</small></span>
                  <ArrowUpRight size={14} />
                </div>
                <div className={styles.outputRow}>
                  <span className={styles.outputIcon}><Gauge size={15} /></span>
                  <span><strong>Suggested priority</strong><small>With a visible rule explanation</small></span>
                  <ArrowUpRight size={14} />
                </div>
                <p className={styles.outputDisclaimer}>
                  These are planned output types. No live prediction is available until a trained model is registered.
                </p>
              </section>

              <div className={styles.modelSelectionNote}>
                <span className={styles.noteIcon}><Clock3 size={15} /></span>
                <span>
                  <strong>Current build stage</strong>
                  <small>{selectedModel?.shortName} selected · Live intent classification</small>
                </span>
              </div>
            </aside>
          </div>

          <footer className={styles.pageFooter}>
            <span>SUPPORTIQ / CUSTOMER SIGNAL INTELLIGENCE</span>
            <span>WORKBENCH FOUNDATION · BUILD 0.1.0</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

