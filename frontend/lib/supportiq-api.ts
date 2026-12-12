const configuredApiBaseUrl =
  process.env.NEXT_PUBLIC_SUPPORTIQ_API_URL?.trim();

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
}

export interface ModelInfoResponse {
  api_version: string;
  inference_enabled: boolean;
  models: Array<{
    id: "tfidf" | "distilbert";
    name: string;
    status: "not_trained" | "trained" | "registered";
    available: boolean;
  }>;
  note: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readString(value: unknown): string | undefined {
  return typeof value === "string" && value.length > 0
    ? value
    : undefined;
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

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
    cache: "no-store",
    signal: signal ?? init.signal,
  });

  let payload: unknown = null;

  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const root = isRecord(payload) ? payload : undefined;
    const apiError =
      root && isRecord(root.error) ? root.error : undefined;

    const code =
      readString(apiError?.code) ?? `HTTP_${response.status}`;

    const message =
      readString(apiError?.message) ??
      `SupportIQ API returned HTTP ${response.status}.`;

    const requestId =
      readString(apiError?.request_id) ??
      response.headers.get("X-Request-ID");

    throw new SupportIQApiError(
      response.status,
      code,
      message,
      requestId,
    );
  }

  if (payload === null) {
    throw new Error(
      "SupportIQ API returned an empty or invalid JSON response.",
    );
  }

  return payload as T;
}

export function getReadiness(
  signal?: AbortSignal,
): Promise<ReadinessResponse> {
  return requestJson<ReadinessResponse>(
    "/health/ready",
    { method: "GET" },
    signal,
  );
}

export function getModelInfo(
  signal?: AbortSignal,
): Promise<ModelInfoResponse> {
  return requestJson<ModelInfoResponse>(
    "/api/v1/model-info",
    { method: "GET" },
    signal,
  );
}

export function requestAnalysis(
  payload: AnalysisRequest,
): Promise<unknown> {
  return requestJson<unknown>("/api/v1/analyze", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}