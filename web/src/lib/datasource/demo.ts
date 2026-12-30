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

// `demo` mode: every method reads a static JSON file under /public/fixtures,
// exported from the same Python fixture pipeline the CLI's `nexus demo`
// command runs (see scripts/export_web_fixtures.py). No backend required —
// this is what powers the public Vercel deployment.

async function loadFixture<T>(name: string): Promise<T> {
  // Relative fetch works both server-side (RSC) and client-side in Next.js
  // when given a root-relative path; on the server we need an absolute base.
  const base = typeof window === "undefined" ? (process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000") : "";
  const res = await fetch(`${base}/fixtures/${name}.json`, { cache: "force-cache" });
  if (!res.ok) {
    throw new Error(`Demo fixture '${name}' not found at /fixtures/${name}.json (did you run scripts/export_web_fixtures.py?)`);
  }
  return res.json() as Promise<T>;
}

export const demoDataSource: NexusDataSource = {
  mode: "demo",

  async getScenarios() {
    return loadFixture<ScenarioSummary[]>("scenarios");
  },

  async runCampaign() {
    // Demo mode "replays" the single recorded run regardless of scenario_id —
    // there's exactly one bundled transcript (assumed_breach).
    return loadFixture<CampaignRun>("campaign_run");
  },

  async analyzeGraph() {
    return loadFixture<GraphAnalyzeResult>("graph_analyze");
  },

  async validateDetections() {
    return loadFixture<DetectValidateResult>("detect_validate");
  },

  async getLatestReport() {
    return loadFixture<CampaignReport>("report_latest");
  },

  async getEngineStatus() {
    return loadFixture<EngineStatus>("engine_status");
  },

  async getLabStatus() {
    return loadFixture<LabStatus>("lab_status");
  },
};
