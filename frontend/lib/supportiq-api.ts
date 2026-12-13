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

export function getModelInfo(signal?: AbortSignal): Promise<ModelInfoResponse> {
  return requestJson<ModelInfoResponse>(
    "/api/v1/model-info",
    { method: "GET" },
    signal,
  );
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
