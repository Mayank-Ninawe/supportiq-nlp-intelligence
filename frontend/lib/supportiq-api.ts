const configuredApiBaseUrl = process.env.NEXT_PUBLIC_SUPPORTIQ_API_URL?.trim();

const API_BASE_URL = (
  configuredApiBaseUrl || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export type ModelMode = "tfidf" | "distilbert" | "both";

export interface AnalysisRequest {
  text: string;
  model: ModelMode;
}

export interface ReadinessResponse {
  status: string;
  service: string;
  api_version: string;
  capabilities: {
    metadata: boolean;
    analysis: boolean;
  };
  analysis_status: string;
  available_models?: string[];
}

export interface ModelInfoResponse {
  api_version: string;
  inference_enabled: boolean;
  models: Array<{
    id: "tfidf" | "distilbert";
    name: string;
    status: "not_trained" | "trained" | "registered" | "load_failed";
    available: boolean;
    model_version?: string | null;
    device?: "cpu" | "cuda" | null;
    error_code?: string | null;
  }>;
  note: string;
}

type ProviderStatus = "not_trained" | "trained" | "registered" | "load_failed";

export interface TopKPrediction {
  intent: string;
  score: number;
}

export interface ModelPrediction {
  model_version: string;
  intent: string;
  score: number | null;
  score_semantics: "uncalibrated_probability" | "unavailable";
  top_k: TopKPrediction[];
  latency_ms: number;
  device: "cpu" | "cuda";
}

export interface AnalysisResponse {
  request_id: string;
  model_results: Partial<Record<"tfidf" | "distilbert", ModelPrediction>>;
  decision_model_requested: "tfidf" | "distilbert" | null;
  decision_model_applied: boolean;
  result_scope: "intent_classification_only";
  status: "success";
  note: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readString(value: unknown): string | undefined {
  return typeof value === "string" && value.length > 0 ? value : undefined;
}

function isTopKPrediction(value: unknown): value is TopKPrediction {
  return (
    isRecord(value) &&
    typeof value.intent === "string" &&
    typeof value.score === "number" &&
    Number.isFinite(value.score) &&
    value.score >= 0 &&
    value.score <= 1
  );
}

function isModelPrediction(value: unknown): value is ModelPrediction {
  return (
    isRecord(value) &&
    typeof value.model_version === "string" &&
    typeof value.intent === "string" &&
    (value.score === null ||
      (typeof value.score === "number" &&
        Number.isFinite(value.score) &&
        value.score >= 0 &&
        value.score <= 1)) &&
    (value.score_semantics === "uncalibrated_probability" ||
      value.score_semantics === "unavailable") &&
    Array.isArray(value.top_k) &&
    value.top_k.every(isTopKPrediction) &&
    typeof value.latency_ms === "number" &&
    Number.isFinite(value.latency_ms) &&
    value.latency_ms >= 0 &&
    (value.device === "cpu" || value.device === "cuda")
  );
}

function isAnalysisResponse(value: unknown): value is AnalysisResponse {
  if (!isRecord(value) || !isRecord(value.model_results)) return false;
  const modelEntries = Object.entries(value.model_results);
  return (
    typeof value.request_id === "string" &&
    modelEntries.length > 0 &&
    modelEntries.every(
      ([modelId, prediction]) =>
        (modelId === "tfidf" || modelId === "distilbert") &&
        isModelPrediction(prediction),
    ) &&
    (value.decision_model_requested === null ||
      value.decision_model_requested === "tfidf" ||
      value.decision_model_requested === "distilbert") &&
    typeof value.decision_model_applied === "boolean" &&
    value.result_scope === "intent_classification_only" &&
    value.status === "success" &&
    typeof value.note === "string"
  );
}

export type InferenceAvailability = "ready" | "degraded" | "unavailable";

export interface CapabilityModule {
  module_id: string;
  status: string;
  version: string | null;
  details: string[];
}

export interface CapabilityModelProvider {
  model_id: "tfidf" | "distilbert";
  name: string;
  status: ProviderStatus;
  available: boolean;
  model_version?: string | null;
  device?: "cpu" | "cuda" | null;
  error_code?: string | null;
}

export interface CapabilitiesResponse {
  inference_status: InferenceAvailability;
  modules: CapabilityModule[];
  model_providers: CapabilityModelProvider[];
  endpoints: Array<{ method: string; path: string; module_id: string; purpose: string }>;
  policy_version: string;
  taxonomy_version: string;
  extractor_version: string;
  production_model_selected: string | null;
  note: string;
}

export interface BusinessDecisionRequest {
  text: string;
  model: ModelMode;
  decision_model?: "tfidf" | "distilbert" | null;
}

export interface BusinessObjectMatch {
  entity_type: "BUSINESS_OBJECT";
  canonical_value: string;
  matched_text: string;
  start: number;
  end: number;
}

export interface StructuredSlotMatch {
  slot_type: "TRANSACTION_ID" | "ORDER_ID" | "INVOICE_ID" | "AMOUNT" | "DATE";
  text: string;
  normalized_value: string;
  pattern_id: string;
  start: number;
  end: number;
}

export interface SignalMatch {
  signal_code: string;
  matched_text: string;
  start: number;
  end: number;
}

export interface DecisionSignalAssessment extends SignalMatch {
  status: "active" | "negated" | "resolved";
  status_reason: string;
}

export interface BusinessDecisionResponse {
  request_id: string;
  policy_version: string;
  taxonomy_version: string;
  model_results: Partial<Record<"tfidf" | "distilbert", ModelPrediction>>;
  model_agreement: "single_model" | "agreement" | "disagreement";
  selected_model: "tfidf" | "distilbert" | "consensus" | null;
  base_intent: string | null;
  refined_intent: string | null;
  final_intent: string | null;
  issue_category: string | null;
  refinement_rule_id: string | null;
  refinement_explanation: string;
  signal_assessments: DecisionSignalAssessment[];
  extraction: {
    business_objects: BusinessObjectMatch[];
    slots: StructuredSlotMatch[];
    signals: SignalMatch[];
    counts: { business_objects: number; structured_slots: number; signals: number };
  };
  ranking_margin: number | null;
  ranking_margin_semantics: string;
  priority: "P1" | "P2" | "P3" | "P4";
  priority_rule_id: string;
  priority_explanation: string;
  priority_evidence: DecisionSignalAssessment[];
  decision_reasons: Array<{ code: string; message: string }>;
  needs_review: boolean;
  needs_review_reasons: string[];
  decision_status: "classified" | "needs_review" | "unresolved";
  result_scope: "business_intelligence_decision";
  status: "success";
  note: string;
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}

function isSpan(
  value: unknown,
  matchedField: "matched_text" | "text",
): value is Record<string, unknown> {
  return (
    isRecord(value) &&
    typeof value[matchedField] === "string" &&
    typeof value.start === "number" &&
    typeof value.end === "number" &&
    Number.isInteger(value.start) &&
    Number.isInteger(value.end) &&
    value.start >= 0 &&
    value.end > value.start
  );
}

function isDecisionSignalAssessment(value: unknown): boolean {
  return (
    isSpan(value, "matched_text") &&
    typeof value.signal_code === "string" &&
    ["active", "negated", "resolved"].includes(String(value.status)) &&
    typeof value.status_reason === "string"
  );
}

function isBusinessDecisionResponse(value: unknown): value is BusinessDecisionResponse {
  if (!isRecord(value) || !isRecord(value.model_results) || !isRecord(value.extraction)) return false;
  const modelEntries = Object.entries(value.model_results);
  const extraction = value.extraction;
  const counts = extraction.counts;
  return (
    typeof value.request_id === "string" &&
    typeof value.policy_version === "string" &&
    typeof value.taxonomy_version === "string" &&
    modelEntries.length > 0 &&
    modelEntries.every(([id, prediction]) =>
      (id === "tfidf" || id === "distilbert") && isModelPrediction(prediction)
    ) &&
    ["single_model", "agreement", "disagreement"].includes(String(value.model_agreement)) &&
    (value.selected_model === null || ["tfidf", "distilbert", "consensus"].includes(String(value.selected_model))) &&
    (value.base_intent === null || typeof value.base_intent === "string") &&
    (value.refined_intent === null || typeof value.refined_intent === "string") &&
    (value.final_intent === null || typeof value.final_intent === "string") &&
    (value.issue_category === null || typeof value.issue_category === "string") &&
    (value.refinement_rule_id === null || typeof value.refinement_rule_id === "string") &&
    typeof value.refinement_explanation === "string" &&
    Array.isArray(value.signal_assessments) && value.signal_assessments.every(isDecisionSignalAssessment) &&
    Array.isArray(extraction.business_objects) && extraction.business_objects.every((item) => isSpan(item, "matched_text")) &&
    extraction.business_objects.every((item) => item.entity_type === "BUSINESS_OBJECT" && typeof item.canonical_value === "string") &&
    Array.isArray(extraction.slots) && extraction.slots.every((item) => isSpan(item, "text")) &&
    extraction.slots.every((item) => typeof item.slot_type === "string" && typeof item.normalized_value === "string" && typeof item.pattern_id === "string") &&
    Array.isArray(extraction.signals) && extraction.signals.every((item) => isSpan(item, "matched_text")) &&
    extraction.signals.every((item) => typeof item.signal_code === "string") &&
    isRecord(counts) && Number.isInteger(counts.business_objects) && Number.isInteger(counts.structured_slots) && Number.isInteger(counts.signals) &&
    (value.ranking_margin === null || (typeof value.ranking_margin === "number" && Number.isFinite(value.ranking_margin))) &&
    typeof value.ranking_margin_semantics === "string" &&
    ["P1", "P2", "P3", "P4"].includes(String(value.priority)) &&
    typeof value.priority_rule_id === "string" &&
    typeof value.priority_explanation === "string" &&
    Array.isArray(value.priority_evidence) && value.priority_evidence.every(isDecisionSignalAssessment) &&
    Array.isArray(value.decision_reasons) && value.decision_reasons.every((item) => isRecord(item) && typeof item.code === "string" && typeof item.message === "string") &&
    typeof value.needs_review === "boolean" &&
    isStringArray(value.needs_review_reasons) &&
    ["classified", "needs_review", "unresolved"].includes(String(value.decision_status)) &&
    value.result_scope === "business_intelligence_decision" &&
    value.status === "success" &&
    typeof value.note === "string"
  );
}

function isCapabilitiesResponse(value: unknown): value is CapabilitiesResponse {
  if (!isRecord(value)) return false;
  return (
    ["ready", "degraded", "unavailable"].includes(String(value.inference_status)) &&
    Array.isArray(value.modules) && value.modules.every((item) =>
      isRecord(item) && typeof item.module_id === "string" && typeof item.status === "string" &&
      (item.version === null || typeof item.version === "string") && isStringArray(item.details)
    ) &&
    Array.isArray(value.model_providers) && value.model_providers.every((item) =>
      isRecord(item) && ["tfidf", "distilbert"].includes(String(item.model_id)) &&
      typeof item.name === "string" &&
      ["not_trained", "trained", "registered", "load_failed"].includes(String(item.status)) &&
      typeof item.available === "boolean" &&
      (item.model_version === undefined || item.model_version === null || typeof item.model_version === "string") &&
      (item.device === undefined || item.device === null || item.device === "cpu" || item.device === "cuda") &&
      (item.error_code === undefined || item.error_code === null || typeof item.error_code === "string")
    ) &&
    Array.isArray(value.endpoints) && value.endpoints.every((item) =>
      isRecord(item) && typeof item.method === "string" && typeof item.path === "string" &&
      typeof item.module_id === "string" && typeof item.purpose === "string"
    ) &&
    typeof value.policy_version === "string" &&
    typeof value.taxonomy_version === "string" &&
    typeof value.extractor_version === "string" &&
    (value.production_model_selected === null || typeof value.production_model_selected === "string") &&
    typeof value.note === "string"
  );
}

function isModelInfoResponse(value: unknown): value is ModelInfoResponse {
  return (
    isRecord(value) &&
    typeof value.api_version === "string" &&
    typeof value.inference_enabled === "boolean" &&
    Array.isArray(value.models) &&
    value.models.every((item) =>
      isRecord(item) &&
      (item.id === "tfidf" || item.id === "distilbert") &&
      typeof item.name === "string" &&
      ["not_trained", "trained", "registered", "load_failed"].includes(String(item.status)) &&
      typeof item.available === "boolean" &&
      (item.model_version === undefined || item.model_version === null || typeof item.model_version === "string") &&
      (item.device === undefined || item.device === null || item.device === "cpu" || item.device === "cuda") &&
      (item.error_code === undefined || item.error_code === null || typeof item.error_code === "string")
    ) &&
    typeof value.note === "string"
  );
}

export class SupportIQApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;

  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
  ) {
    super(message);
    this.name = "SupportIQApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  signal?: AbortSignal,
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
      cache: "no-store",
      signal: signal ?? init.signal,
    });
  } catch {
    throw new Error(
      "Could not reach the SupportIQ API. Confirm FastAPI is running and NEXT_PUBLIC_SUPPORTIQ_API_URL is correct.",
    );
  }

  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const root = isRecord(payload) ? payload : undefined;
    const apiError = root && isRecord(root.error) ? root.error : undefined;
    const code = readString(apiError?.code) ?? `HTTP_${response.status}`;
    const message =
      readString(apiError?.message) ??
      `SupportIQ API returned HTTP ${response.status}.`;
    const requestId =
      readString(apiError?.request_id) ??
      response.headers.get("X-Request-ID");
    throw new SupportIQApiError(response.status, code, message, requestId);
  }

  if (payload === null) {
    throw new Error("SupportIQ API returned an empty or invalid JSON response.");
  }
  return payload as T;
}

export function getReadiness(signal?: AbortSignal): Promise<ReadinessResponse> {
  return requestJson<ReadinessResponse>(
    "/health/ready",
    { method: "GET" },
    signal,
  );
}

export async function getModelInfo(signal?: AbortSignal): Promise<ModelInfoResponse> {
  const result = await requestJson<unknown>("/api/v1/model-info", { method: "GET" }, signal);
  if (!isModelInfoResponse(result)) {
    throw new Error("SupportIQ API returned a response that does not match the model-info contract.");
  }
  return result;
}

export async function requestAnalysis(
  payload: AnalysisRequest,
): Promise<AnalysisResponse> {
  const result = await requestJson<unknown>("/api/v1/analyze", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!isAnalysisResponse(result)) {
    throw new Error(
      "SupportIQ API returned a response that does not match the Phase 11 analysis contract.",
    );
  }
  return result;
}

export async function requestBusinessDecision(
  payload: BusinessDecisionRequest,
): Promise<BusinessDecisionResponse> {
  const result = await requestJson<unknown>("/api/v1/decide", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!isBusinessDecisionResponse(result)) {
    throw new Error("SupportIQ API returned a response that does not match the Phase 12 business-decision contract.");
  }
  return result;
}

export async function getCapabilities(signal?: AbortSignal): Promise<CapabilitiesResponse> {
  const result = await requestJson<unknown>("/api/v1/capabilities", { method: "GET" }, signal);
  if (!isCapabilitiesResponse(result)) {
    throw new Error("SupportIQ API returned a response that does not match the Phase 13 capabilities contract.");
  }
  return result;
}
