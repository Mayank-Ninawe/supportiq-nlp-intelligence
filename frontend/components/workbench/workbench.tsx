"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronRight,
  CircleHelp,
  Clock3,
  FileText,
  Gauge,
  Inbox,
  Layers3,
  LockKeyhole,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  Workflow,
} from "lucide-react";
import styles from "./workbench.module.css";

type ModelMode = "tfidf" | "distilbert" | "both";
type Feedback = { kind: "error" | "prepared"; message: string } | null;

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

  const selectedModel = modelOptions.find((option) => option.value === modelMode);
  const messageLength = message.length;
  const remainingCharacters = MAX_MESSAGE_LENGTH - messageLength;

  function handleSampleSelect(sample: SampleTicket) {
    setMessage(sample.text);
    setSelectedSample(sample.id);
    setFeedback(null);
  }

  function handleMessageChange(value: string) {
    setMessage(value);
    setSelectedSample(null);
    setFeedback(null);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const normalizedMessage = message.trim();

    if (normalizedMessage.length < MIN_MESSAGE_LENGTH) {
      setFeedback({
        kind: "error",
        message: `Enter at least ${MIN_MESSAGE_LENGTH} characters so the ticket contains enough context to prepare.`,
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

    setFeedback({
      kind: "prepared",
      message:
        "Your message is ready. The analysis service is not connected in this phase, so no model has run and no prediction has been generated.",
    });
  }

  function handleClear() {
    setMessage("");
    setSelectedSample(null);
    setFeedback(null);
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
              <strong>Local preview</strong>
              <small>Your message stays in this browser.</small>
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
            <span className={styles.previewPill}>
              <span className={styles.previewDot} />
              FRONTEND PREVIEW
            </span>
            <span className={styles.topbarDivider} />
            <span className={styles.topbarVersion}>BUILD 0.1.0</span>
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
                Add a support message and prepare it for review. SupportIQ is designed to make the issue, useful details and next steps easier to understand.
              </p>
            </div>
            <div className={styles.introAside}>
              <span className={styles.introAsideIndex}>01 / WORKBENCH</span>
              <span className={styles.introAsideText}>A clearer view of every support signal.</span>
            </div>
          </section>

          <div className={styles.workspaceGrid}>
            <section className={styles.inputColumn} aria-label="Ticket preparation">
              <form className={styles.ticketPanel} onSubmit={handleSubmit} noValidate>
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
                    {messageLength.toLocaleString()} / {MAX_MESSAGE_LENGTH.toLocaleString()}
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
                    <span>No message is sent to a server in this preview.</span>
                  </div>
                  <div className={styles.submitActions}>
                    <button type="button" className={styles.clearButton} onClick={handleClear}>
                      Clear
                    </button>
                    <button type="submit" className={styles.submitButton}>
                      Prepare analysis <ArrowRight size={16} />
                    </button>
                  </div>
                </div>

                {feedback ? (
                  <div
                    className={`${styles.feedback} ${feedback.kind === "error" ? styles.feedbackError : styles.feedbackPrepared}`}
                    role={feedback.kind === "error" ? "alert" : "status"}
                    aria-live="polite"
                  >
                    <span className={styles.feedbackIcon}>
                      {feedback.kind === "error" ? <CircleHelp size={16} /> : <Check size={16} />}
                    </span>
                    <span>{feedback.message}</span>
                  </div>
                ) : null}
              </form>

              <div className={styles.privacyStrip}>
                <LockKeyhole size={15} />
                <p>
                  <strong>Keep sensitive details out of this preview.</strong> The current workbench validates input locally. A real analysis API will be connected in a later phase.
                </p>
              </div>
            </section>

            <aside className={styles.guideColumn} aria-label="How SupportIQ works">
              <section className={styles.guidePanel}>
                <div className={styles.guidePanelHeader}>
                  <span className={styles.guideKicker}>A SIMPLE REVIEW FLOW</span>
                  <Workflow size={18} />
                </div>
                <h2>From message to understanding.</h2>
                <p className={styles.guideIntro}>
                  The system separates language analysis from business decisions, so the result stays easier to review.
                </p>

                <div className={styles.flowList}>
                  <div className={styles.flowItem}>
                    <span className={styles.flowNumber}>01</span>
                    <span className={styles.flowIcon}><FileText size={16} /></span>
                    <span className={styles.flowCopy}>
                      <strong>Understand the issue</strong>
                      <small>Predict the customer&apos;s intent from the message.</small>
                    </span>
                  </div>
                  <div className={styles.flowConnector} />
                  <div className={styles.flowItem}>
                    <span className={styles.flowNumber}>02</span>
                    <span className={styles.flowIcon}><ScanIcon /></span>
                    <span className={styles.flowCopy}>
                      <strong>Find useful details</strong>
                      <small>Identify business objects and structured information.</small>
                    </span>
                  </div>
                  <div className={styles.flowConnector} />
                  <div className={styles.flowItem}>
                    <span className={styles.flowNumber}>03</span>
                    <span className={styles.flowIcon}><Activity size={16} /></span>
                    <span className={styles.flowCopy}>
                      <strong>Explain the urgency</strong>
                      <small>Apply visible business rules to suggest a priority.</small>
                    </span>
                  </div>
                </div>

                <div className={styles.guideFootnote}>
                  <Sparkles size={14} />
                  <span>Evidence first. No hidden priority guess.</span>
                </div>
              </section>

              <section className={styles.outputPanel}>
                <div className={styles.outputPanelTop}>
                  <span className={styles.guideKicker}>WHAT YOU WILL SEE</span>
                  <span className={styles.outputIllustrative}>OUTPUT PREVIEW</span>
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
                  These are planned output types, not live predictions. The models are not connected yet.
                </p>
              </section>

              <div className={styles.modelSelectionNote}>
                <span className={styles.noteIcon}><Clock3 size={15} /></span>
                <span>
                  <strong>Current build stage</strong>
                  <small>{selectedModel?.shortName} selected · Local input preparation only</small>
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

function ScanIcon() {
  return <Layers3 size={16} />;
}
