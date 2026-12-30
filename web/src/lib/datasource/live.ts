import type {
  CampaignReport,
  CampaignRun,
  DetectValidateResult,
  EngineStatus,
  GraphAnalyzeResult,
  LabStatus,
  ScenarioSummary,
} from "@/lib/types";
import type { NexusDataSource } from "./types";

// `live` mode: talks to the FastAPI control API (src/nexus/api/app.py).

const API_BASE = process.env.NEXT_PUBLIC_NEXUS_API_URL ?? "http://localhost:8000";
const API_TOKEN = process.env.NEXT_PUBLIC_NEXUS_API_TOKEN ?? "";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { ...(init?.headers as Record<string, string>) };
  if (API_TOKEN) headers.Authorization = `Bearer ${API_TOKEN}`;

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers, cache: "no-store" });
  if (!res.ok) {
    throw new Error(`NEXUS API error ${res.status} on ${path}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export const liveDataSource: NexusDataSource = {
  mode: "live",

  async getScenarios() {
    return apiFetch<ScenarioSummary[]>("/scenarios");
  },

  async runCampaign(scenarioId: string) {
    return apiFetch<CampaignRun>(`/campaigns/run?scenario_id=${encodeURIComponent(scenarioId)}&dry_run=true`, {
      method: "POST",
    });
  },

  async analyzeGraph() {
    return apiFetch<GraphAnalyzeResult>("/graph/analyze");
  },

  async validateDetections(scenarioId: string) {
    return apiFetch<DetectValidateResult>(`/detect/validate?scenario_id=${encodeURIComponent(scenarioId)}`);
  },

  async getLatestReport(scenarioId: string) {
    return apiFetch<CampaignReport>(`/reports/latest?scenario_id=${encodeURIComponent(scenarioId)}`);
  },

  async getEngineStatus() {
    return apiFetch<EngineStatus>("/engine/status");
  },

  async getLabStatus() {
    return apiFetch<LabStatus>("/lab/status");
  },
};
