import type {
  CampaignReport,
  CampaignRun,
  DetectValidateResult,
  EngineStatus,
  GraphAnalyzeResult,
  LabStatus,
  ScenarioSummary,
} from "@/lib/types";

/** The single interface every dashboard component is written against.
 * `live` and `demo` implementations are interchangeable. */
export interface NexusDataSource {
  mode: "live" | "demo";
  getScenarios(): Promise<ScenarioSummary[]>;
  runCampaign(scenarioId: string): Promise<CampaignRun>;
  analyzeGraph(): Promise<GraphAnalyzeResult>;
  validateDetections(scenarioId: string): Promise<DetectValidateResult>;
  getLatestReport(scenarioId: string): Promise<CampaignReport>;
  getEngineStatus(): Promise<EngineStatus>;
  getLabStatus(): Promise<LabStatus>;
}
