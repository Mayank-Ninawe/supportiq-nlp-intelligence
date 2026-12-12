"use client";

import dynamic from "next/dynamic";
import { useRef, useState } from "react";
import {
  Activity,
  Gauge,
  MessageSquareText,
  ScanSearch,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGSAP } from "@gsap/react";

import type { PrismStage } from "./signal-prism.types";
import styles from "./signal-prism.module.css";

gsap.registerPlugin(ScrollTrigger, useGSAP);

const SignalPrismScene = dynamic(
  () => import("./signal-prism-scene"),
  {
    ssr: false,
    loading: () => (
      <div className={styles.sceneLoading} role="status">
        <span className={styles.loadingGlyph} aria-hidden="true" />
        <span>Preparing the visual model</span>
      </div>
    ),
  },
);

type StageConfig = {
  id: PrismStage;
  number: string;
  label: string;
  title: string;
  description: string;
  icon: LucideIcon;
};

const stages: StageConfig[] = [
  {
    id: "intent",
    number: "01",
    label: "INTENT",
    title: "Understand the issue",
    description:
      "A selected classifier predicts the ticket's base intent from the customer's original message.",
    icon: MessageSquareText,
  },
  {
    id: "entities",
    number: "02",
    label: "DETAILS",
    title: "Find useful details",
    description:
      "An independent extraction step identifies business objects and structured values such as IDs, amounts and dates.",
    icon: ScanSearch,
  },
  {
    id: "priority",
    number: "03",
    label: "PRIORITY",
    title: "Explain the urgency",
    description:
      "Visible business rules combine relevant signals into a suggested priority. This is a rules-engine decision, not a Transformer label.",
    icon: Gauge,
  },
];

type SignalPrismPanelProps = {
  className?: string;
};

export default function SignalPrismPanel({
  className,
}: SignalPrismPanelProps) {
  const [activeStage, setActiveStage] = useState<PrismStage>("intent");
  const prefersReducedMotion = useReducedMotion();
  const reduceMotion = Boolean(prefersReducedMotion);
  const panelRef = useRef<HTMLElement | null>(null);

  const currentStage = stages.find((stage) => stage.id === activeStage) ?? stages[0];

  // A small, one-time reveal only. The page keeps native scrolling and is never pinned.
  useGSAP(
    () => {
      const panel = panelRef.current;
      if (!panel || reduceMotion) return;

      gsap.fromTo(
        panel,
        { opacity: 0.94, y: 9 },
        {
          opacity: 1,
          y: 0,
          duration: 0.42,
          ease: "power2.out",
          scrollTrigger: {
            trigger: panel,
            start: "top 92%",
            once: true,
          },
        },
      );
    },
    {
      scope: panelRef,
      dependencies: [reduceMotion],
      revertOnUpdate: true,
    },
  );

  return (
    <section
      ref={panelRef}
      className={`${styles.prismPanel} ${className ?? ""}`.trim()}
      aria-labelledby="signal-prism-title"
    >
      <div className={styles.prismPanelTop}>
        <span className={styles.prismEyebrow}>SIGNAL PRISM / INTERACTIVE STUDY</span>
        <span className={styles.visualOnlyBadge}>VISUAL MODEL · NOT A PREDICTION</span>
      </div>

      <div className={styles.sceneFrame} aria-hidden="true">
        <div className={styles.sceneGrid} />
        <SignalPrismScene
          activeStage={activeStage}
          onStageSelect={setActiveStage}
          reducedMotion={reduceMotion}
        />
        <div className={styles.sceneCoordinates}>
          <span>CORE / SIGNAL</span>
          <span>03 STAGES</span>
        </div>
      </div>

      <div className={styles.stageControls} role="group" aria-label="Explore analysis stages">
        {stages.map((stage) => {
          const Icon = stage.icon;
          const isActive = activeStage === stage.id;

          return (
            <button
              key={stage.id}
              type="button"
              className={`${styles.stageButton} ${isActive ? styles.stageButtonActive : ""}`}
              onClick={() => setActiveStage(stage.id)}
              aria-pressed={isActive}
              aria-controls="signal-prism-stage-detail"
            >
              <span className={styles.stageButtonTop}>
                <span className={styles.stageNumber}>{stage.number}</span>
                <Icon size={14} strokeWidth={1.8} aria-hidden="true" />
              </span>
              <span className={styles.stageButtonLabel}>{stage.label}</span>
              <span className={styles.stageButtonIndicator} aria-hidden="true" />
            </button>
          );
        })}
      </div>

      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={currentStage.id}
          id="signal-prism-stage-detail"
          className={styles.stageDetail}
          initial={reduceMotion ? false : { opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={reduceMotion ? undefined : { opacity: 0, y: -4 }}
          transition={{ duration: reduceMotion ? 0 : 0.18, ease: "easeOut" }}
          aria-live="polite"
          aria-atomic="true"
        >
          <div className={styles.stageDetailHeading}>
            <span>{currentStage.number} / {currentStage.label}</span>
            <h3 id="signal-prism-title">{currentStage.title}</h3>
          </div>
          <p>{currentStage.description}</p>
        </motion.div>
      </AnimatePresence>

      <div className={styles.prismPanelFoot}>
        <span><Activity size={12} aria-hidden="true" /> EVIDENCE-LED PIPELINE</span>
        <span>NO MODEL INFERENCE IN THIS PHASE</span>
      </div>
    </section>
  );
}
