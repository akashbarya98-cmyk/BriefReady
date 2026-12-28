import type {
  AnalyzeRequest,
  AnalyzeResponse,
  HealthResponse,
  UpdateBriefRequest,
  UpdateBriefResponse,
} from "../types/brief";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  let detail = `Request failed with status ${response.status}.`;
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string" && body.detail.trim()) {
      detail = body.detail;
    } else if (Array.isArray(body.detail) && body.detail.length > 0) {
      const first = body.detail[0] as { msg?: string };
      if (first?.msg) {
        detail = first.msg;
      }
    }
  } catch {
    // Ignore non-JSON error bodies
  }
  return new ApiError(response.status, detail);
}

async function requestJson<T>(
  path: string,
  options: RequestInit & { timeoutMs?: number } = {}
): Promise<T> {
  const { timeoutMs = 45000, ...fetchOptions } = options;
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...fetchOptions,
      signal: controller.signal,
    });

    if (!response.ok) {
      throw await parseErrorResponse(response);
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(
        408,
        "Request timed out. The backend may be waking up from a cold start — please try again."
      );
    }
    throw new ApiError(
      0,
      "Unable to reach the BriefReady backend. Check that the API server is running."
    );
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export async function checkHealth(timeoutMs = 8000): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/health", {
    method: "GET",
    headers: { Accept: "application/json" },
    timeoutMs,
  });
}

export async function analyzeRequest(
  payload: AnalyzeRequest
): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>("/analyze", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
    timeoutMs: 90000,
  });
}

export async function updateBrief(
  payload: UpdateBriefRequest
): Promise<UpdateBriefResponse> {
  return requestJson<UpdateBriefResponse>("/update", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
    timeoutMs: 90000,
  });
}
