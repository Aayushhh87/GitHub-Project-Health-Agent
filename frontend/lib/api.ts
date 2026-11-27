import type { AnalysisRequest, HealthReport } from "../types/report";

const configuredApiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
const apiBaseUrl = (
  configuredApiBaseUrl ||
  (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000")
).replace(/\/+$/, "");

const backendConnectionHint =
  "Check that Vercel's NEXT_PUBLIC_API_BASE_URL (or BACKEND_URL for the /api rewrite) uses the public Render service URL, and that Render allows this Vercel origin.";

export async function analyzeRepository(
  repositoryUrl: string,
): Promise<HealthReport> {
  let response: Response;
  let rawBody: string;
  try {
    response = await fetch(`${apiBaseUrl}/api/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        repository_url: repositoryUrl,
      } satisfies AnalysisRequest),
    });
    rawBody = await response.text();
  } catch {
    throw new Error(
      `Could not reach the analysis backend. ${backendConnectionHint}`,
    );
  }

  const contentType = response.headers.get("content-type") ?? "";

  if (!contentType.includes("application/json")) {
    throw new Error(
      `The analysis backend returned an unexpected response (HTTP ${response.status}). ${backendConnectionHint}`,
    );
  }

  let payload:
    | HealthReport
    | { detail?: string; error?: string }
    | null;

  try {
    payload = JSON.parse(rawBody);
  } catch {
    throw new Error(
      `Backend returned invalid JSON (HTTP ${response.status}).`,
    );
  }

  if (!response.ok) {
    if (payload && "error" in payload && payload.error) {
      throw new Error(payload.error);
    }

    if (payload && "detail" in payload && payload.detail) {
      throw new Error(payload.detail);
    }

    throw new Error(
      rawBody || `The repository could not be analyzed. HTTP ${response.status}`,
    );
  }

  if (!payload) {
    throw new Error("Backend returned an empty response.");
  }

  return payload as HealthReport;
}
