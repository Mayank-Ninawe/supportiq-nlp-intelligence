
import Link from "next/link";

import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  Check,
  Clock,
  Layers,
  Scan,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const palette = [
  {
    name: "Carbon",
    value: "#151B19",
    usage: "Primary ink and dark surfaces",
    color: "#151B19",
  },
  {
    name: "Carbon raised",
    value: "#202925",
    usage: "Elevated dark surfaces",
    color: "#202925",
  },
  {
    name: "Paper",
    value: "#F1F0E9",
    usage: "Main application canvas",
    color: "#F1F0E9",
  },
  {
    name: "Signal",
    value: "#C9F36B",
    usage: "Primary accent and selected states",
    color: "#C9F36B",
  },
  {
    name: "Alert",
    value: "#D66E52",
    usage: "Important risk and destructive states",
    color: "#D66E52",
  },
];

function BrandMark() {
  return (
    <svg
      className="ds-brand-mark"
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M20 3.5 35 12v16L20 36.5 5 28V12L20 3.5Z"
        stroke="#151B19"
        strokeWidth="1.2"
      />

      <path
        d="m20 9 9.5 5.5v11L20 31l-9.5-5.5v-11L20 9Z"
        fill="#C9F36B"
        stroke="#151B19"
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

function SectionHeading({
  index,
  title,
  description,
}: {
  index: string;
  title: string;
  description: string;
}) {
  return (
    <div className="ds-section-head">
      <div>
        <span className="ds-section-index">
          {index} / DESIGN SYSTEM
        </span>

        <h2 className="ds-section-title">
          {title}
        </h2>
      </div>

      <p className="ds-section-description">
        {description}
      </p>
    </div>
  );
}

export default function DesignSystemPage() {
  return (
    <main className="ds-page">
      <div className="ds-shell">

        {/* Top Navigation */}

        <header className="ds-topbar">
          <Link
            className="ds-brand"
            href="/"
            aria-label="SupportIQ home"
          >
            <BrandMark />

            <span>
              <span className="ds-brand-name">
                SupportIQ
              </span>

              <span
                className="ds-brand-subtitle"
                style={{ display: "block" }}
              >
                CUSTOMER SIGNAL INTELLIGENCE
              </span>
            </span>
          </Link>

          <div className="ds-meta">
            <span className="ds-meta-dot" />
            <span>FOUNDATION / 01</span>
            <span>VISUAL SYSTEM V1.0</span>
          </div>
        </header>

        {/* Hero Section */}

        <section className="ds-hero">
          <div>
            <div className="ds-kicker">
              <span className="ds-kicker-mark" />
              AN INTERFACE FOR MAKING SENSE OF MESSAGES
            </div>

            <h1>
              Make every support signal{" "}
              <em>legible.</em>
            </h1>

            <p className="ds-hero-copy">
              SupportIQ turns unstructured customer language
              into clear, reviewable signals. The visual system
              is calm, precise and deliberately human — built
              to help people understand a ticket, not to make
              them learn another dashboard.
            </p>

            <div className="ds-hero-footnote">
              <Check size={14} strokeWidth={2.2} />
              USER-FIRST / EXPLAINABLE / BUILT FOR CLARITY
            </div>
          </div>

          <div
            className="ds-prism-stage"
            role="img"
            aria-label="Static visual study of the SupportIQ signal prism"
          >
            <div className="ds-prism-grid" />

            <div className="ds-prism" aria-hidden="true">
              <div className="ds-prism-face ds-prism-face--front" />
              <div className="ds-prism-face ds-prism-face--side" />
              <div className="ds-prism-face ds-prism-face--top" />
            </div>

            <span className="ds-prism-caption">
              SIGNAL PRISM / FORM STUDY 001
            </span>
          </div>
        </section>

        {/* Colour System */}

        <section className="ds-section" id="color">
          <SectionHeading
            index="01"
            title="A restrained signal palette."
            description="Warm paper and deep carbon establish the workspace. Signal lime is reserved for actions, focus and meaningful emphasis — never used as decoration everywhere."
          />

          <div className="ds-color-grid">
            {palette.map((color) => (
              <article
                className="ds-color-card"
                key={color.name}
              >
                <div
                  className="ds-color-chip"
                  style={{ background: color.color }}
                />

                <div className="ds-color-info">
                  <span className="ds-color-name">
                    {color.name}
                  </span>

                  <span className="ds-color-value">
                    {color.value}
                  </span>

                  <span className="ds-helper">
                    {color.usage}
                  </span>
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* Typography */}

        <section className="ds-section" id="type">
          <SectionHeading
            index="02"
            title="Clear voice. Technical detail."
            description="Instrument Sans carries the product experience. IBM Plex Mono is used sparingly for identifiers, timestamps, measurements and technical metadata."
          />

          <div className="ds-type-grid">
            <article className="ds-type-card">
              <span className="ds-label">
                PRIMARY / INSTRUMENT SANS
              </span>

              <p className="ds-type-display">
                Understand the signal.
              </p>

              <p className="ds-type-body">
                Customer language can be messy. The interface
                should not be. Use confident headings,
                comfortable line lengths and readable body
                copy to make each next step obvious.
              </p>

              <span className="ds-helper">
                Weights: 400 / 500 / 600 / 700
              </span>
            </article>

            <article className="ds-type-card">
              <span className="ds-label">
                DATA / IBM PLEX MONO
              </span>

              <p className="ds-type-mono">
                MODEL: DISTILBERT-V1
                <br />
                PIPELINE: 01 / ANALYZE
                <br />
                LATENCY: 084 MS
                <br />
                STATUS: READY
              </p>

              <p className="ds-specimen-note">
                Use for compact technical labels only. Never
                set long reading paragraphs in the monospace
                face.
              </p>
            </article>
          </div>
        </section>

        {/* Component System */}

        <section className="ds-section" id="components">
          <SectionHeading
            index="03"
            title="Useful components, not decoration."
            description="Controls have clear hierarchy, labels and states. Every control should communicate what it does and what will happen next."
          />

          <div className="ds-component-grid">

            {/* Action Buttons */}

            <article className="ds-specimen-card">
              <h3>Actions</h3>

              <div className="ds-button-row">
                <button
                  className="ds-button ds-button--primary"
                  type="button"
                >
                  Analyze ticket
                  <ArrowRight size={15} />
                </button>

                <button
                  className="ds-button ds-button--secondary"
                  type="button"
                >
                  View details
                  <ArrowUpRight size={14} />
                </button>

                <button
                  className="ds-button ds-button--signal"
                  type="button"
                >
                  <Sparkles size={14} />
                  Compare models
                </button>
              </div>

              <p className="ds-specimen-note">
                One primary action per region. Secondary
                actions should not compete for attention.
              </p>
            </article>

            {/* Form Fields */}

            <article className="ds-specimen-card">
              <h3>Form fields</h3>

              <div className="ds-field-stack">
                <label
                  className="ds-label"
                  htmlFor="sample-ticket"
                >
                  CUSTOMER MESSAGE
                </label>

                <textarea
                  className="ds-textarea"
                  id="sample-ticket"
                  readOnly
                  value="Payment was deducted twice, but the transaction is still pending."
                />

                <span className="ds-helper">
                  A clear label, readable input and helpful
                  instruction.
                </span>
              </div>
            </article>

            {/* Status and Priority */}

            <article className="ds-specimen-card">
              <h3>Status and priority</h3>

              <div className="ds-status-row">
                <span className="ds-status ds-status--success">
                  <span className="ds-status-dot" />
                  READY
                </span>

                <span className="ds-status ds-status--warning">
                  <Clock size={11} />
                  NEEDS REVIEW
                </span>

                <span className="ds-status ds-status--alert">
                  HIGH PRIORITY
                </span>

                <span className="ds-status ds-status--neutral">
                  DEMO DATA
                </span>
              </div>

              <p className="ds-specimen-note">
                Colour is never the only status signal; text
                labels remain visible.
              </p>
            </article>

            {/* Entity Highlighting */}

            <article className="ds-specimen-card">
              <h3>Entity highlighting</h3>

              <div className="ds-entity-row">
                <span className="ds-entity">
                  Payment · BUSINESS_OBJECT
                </span>

                <span className="ds-entity">
                  Transaction · BUSINESS_OBJECT
                </span>
              </div>

              <p className="ds-specimen-note">
                Extracted spans retain their original text
                and display a clear entity type. This
                specimen is illustrative, not a model result.
              </p>
            </article>
          </div>
        </section>

        {/* Analysis Result */}

        <section className="ds-section" id="analysis">
          <SectionHeading
            index="04"
            title="The result should explain itself."
            description="A support agent should be able to scan the result, see what was extracted and understand why a ticket was flagged — without reading model documentation."
          />

          <article className="ds-result-card">
            <div className="ds-result-head">
              <div className="ds-result-head-title">
                <Scan size={17} />
                TICKET ANALYSIS / EXAMPLE STATE
              </div>

              <span className="ds-status ds-status--neutral">
                ILLUSTRATIVE ONLY
              </span>
            </div>

            <div className="ds-result-body">
              <div className="ds-result-grid">
                <div className="ds-result-cell">
                  <span className="ds-label">
                    PREDICTED INTENT
                  </span>

                  <div className="ds-result-value">
                    Payment issue
                  </div>
                </div>

                <div className="ds-result-cell">
                  <span className="ds-label">
                    PROBLEM CATEGORY
                  </span>

                  <div className="ds-result-value">
                    Billing
                  </div>
                </div>

                <div className="ds-result-cell">
                  <span className="ds-label">
                    PRIORITY
                  </span>

                  <div className="ds-result-value">
                    P2 / High
                  </div>
                </div>
              </div>

              <div style={{ marginTop: 22 }}>
                <span className="ds-label">
                  EXTRACTED BUSINESS OBJECTS
                </span>

                <div
                  className="ds-entity-row"
                  style={{ marginTop: 10 }}
                >
                  <span className="ds-entity">
                    Payment
                  </span>

                  <span className="ds-entity">
                    Transaction
                  </span>
                </div>
              </div>

              <div
                style={{
                  marginTop: 22,
                  paddingTop: 18,
                  borderTop: "1px solid var(--sq-border)",
                }}
              >
                <span className="ds-label">
                  DECISION TRACE
                </span>

                <p
                  className="ds-type-body"
                  style={{ marginBottom: 0 }}
                >
                  Example explanation: a duplicate-deduction
                  signal matched a configured business rule.
                  The final priority is a rule-engine
                  decision, not a Transformer-generated
                  priority label.
                </p>
              </div>
            </div>
          </article>
        </section>

        {/* Design Principles */}

        <section className="ds-section" id="principles">
          <SectionHeading
            index="05"
            title="Three principles guide every screen."
            description="The visual system should feel distinctive without becoming a barrier between the user and the work."
          />

          <div className="ds-principles">
            <div className="ds-principle">
              <strong>
                <Activity
                  size={15}
                  style={{
                    display: "inline",
                    verticalAlign: "-3px",
                    marginRight: 7,
                  }}
                />
                Clarity before novelty
              </strong>

              <span>
                Every visual element earns its place by
                helping a person understand or act.
              </span>
            </div>

            <div className="ds-principle">
              <strong>
                <ShieldCheck
                  size={15}
                  style={{
                    display: "inline",
                    verticalAlign: "-3px",
                    marginRight: 7,
                  }}
                />
                Evidence before confidence
              </strong>

              <span>
                Show model output, extracted text and rule
                evidence honestly. Never imply certainty
                the system cannot support.
              </span>
            </div>

            <div className="ds-principle">
              <strong>
                <Layers
                  size={15}
                  style={{
                    display: "inline",
                    verticalAlign: "-3px",
                    marginRight: 7,
                  }}
                />
                Motion with purpose
              </strong>

              <span>
                Animation explains a transition or
                relationship. It never delays a user&apos;s
                task.
              </span>
            </div>
          </div>
        </section>

        {/* Closing Statement */}

        <section className="ds-section">
          <div className="ds-dark-panel">
            <h3>
              Designed for the person reading the ticket.
            </h3>

            <p>
              SupportIQ is an analytical tool, not a chatbot.
              Its interface should help support teams move
              from a customer&apos;s words to a clear,
              reviewable understanding — with the underlying
              evidence always available.
            </p>
          </div>
        </section>

        {/* Footer */}

        <footer className="ds-footer">
          <span>SUPPORTIQ / DESIGN FOUNDATION</span>
          <span>PHASE 02 · INTERNAL PREVIEW</span>
        </footer>

      </div>
    </main>
  );
}
