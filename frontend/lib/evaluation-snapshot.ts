export type EvaluationMetric = {
  label: string;
  kind: "percentage" | "count";
  tfidf: number;
  distilbert: number;
};

export const evaluationMetrics: EvaluationMetric[] = [
  {
    label: "Accuracy",
    kind: "percentage",
    tfidf: 0.9925864909390445,
    distilbert: 0.9995881383855024,
  },
  {
    label: "Macro precision",
    kind: "percentage",
    tfidf: 0.9925441448885427,
    distilbert: 0.9996296296296298,
  },
  {
    label: "Macro recall",
    kind: "percentage",
    tfidf: 0.991700477601156,
    distilbert: 0.9995791245791246,
  },
  {
    label: "Macro F1",
    kind: "percentage",
    tfidf: 0.9920088044741762,
    distilbert: 0.9996022440243545,
  },
  {
    label: "Weighted F1",
    kind: "percentage",
    tfidf: 0.9925896266294231,
    distilbert: 0.9995879964662097,
  },
  { label: "Test rows", kind: "count", tfidf: 2428, distilbert: 2428 },
  { label: "Intent classes", kind: "count", tfidf: 27, distilbert: 27 },
];

export const pairedEvaluation = {
  mcnemarPValue: 0.0000762939453125,
  bootstrapIterations: 2000,
  accuracyDelta: {
    lower: 0.0037067545304777516,
    upper: 0.010708401976935681,
  },
  macroF1Delta: {
    lower: 0.004190592454293568,
    upper: 0.011739573699229561,
  },
};

export const localBenchmarks = [
  { model: "TF-IDF", device: "CPU", p50Ms: 0.38895, p95Ms: 0.51606 },
  { model: "DistilBERT", device: "CPU", p50Ms: 9.97365, p95Ms: 13.40864 },
  {
    model: "DistilBERT",
    device: "CUDA · RTX 3050 6GB laptop GPU",
    p50Ms: 3.04555,
    p95Ms: 3.50536,
  },
];

export const evaluationSources = [
  "reports/model_comparison/comparative_metrics.json",
  "reports/model_comparison/model_selection_summary.json",
  "reports/model_comparison/statistical_comparison.json",
  "reports/model_comparison/benchmark_metadata.json",
  "reports/model_comparison/manual_review_decision_summary.json",
  "docs/ml/MODEL_SELECTION_REPORT.md",
  "reports/model_evaluation/test_metrics.json",
  "reports/model_evaluation_distilbert/test_metrics.json",
] as const;
