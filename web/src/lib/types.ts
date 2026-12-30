// Shared types for the NEXUS dashboard. These mirror the JSON shapes
// returned by src/nexus/api/app.py exactly, so `live` and `demo` datasource
// implementations are interchangeable without any UI-side mapping.

export interface ScenarioSummary {
  scenario_id: string;
  name: string;
  description: string;
  step_count: number;
}

export type StepStatus = "pending" | "running" | "success" | "failed" | "skipped";

export interface CampaignStep {
  step_id: string;
  name: string;
  technique_id: string;
  tactic: string;
  host: string;
  status: StepStatus;
  started_at: string | null;
  finished_at: string | null;
  stdout: string;
  error: string | null;
}

export interface CampaignRun {
  run_id: string;
  scenario_id: string;
  success_count: number;
  total_count: number;
  steps: CampaignStep[];
}

export type DetectionVerdict = "missed" | "logged_only" | "forwarded" | "detected" | "alerted";

export interface Detection {
  step_id: string;
  technique_id: string;
  technique_name: string;
  tactic: string;
  host: string;
  executed_at: string;
  verdict: DetectionVerdict;
  matched_sigma_rules: string[];
  alert_ids: string[];
  detected_at: string | null;
  mttd_seconds: number | null;
  expected_sources: string[];
  missing_sources: string[];
  notes: string;
  score: number;
}

export interface DetectValidateResult {
  run_id: string;
  coverage_pct: number;
  mean_mttd_seconds: number | null;
  detections: Detection[];
  gaps: Detection[];
}

export interface GraphPath {
  path_id: string;
  nodes: string[];
  length: number;
  total_cost: number;
  techniques: string[];
}

export interface GraphRemediation {
  recommendation: string;
  paths_removed: number;
  relationship: string;
}

export interface CytoscapeElements {
  nodes: { data: Record<string, unknown> }[];
  edges: { data: Record<string, unknown> }[];
}

export interface GraphAnalyzeResult {
  foothold: string;
  high_value_targets: string[];
  path_count: number;
  paths: GraphPath[];
  remediations: GraphRemediation[];
  elements: CytoscapeElements;
}

export interface ScorecardRow {
  assessment: string;
  result: string;
  detail: string;
}

export interface Finding {
  finding_id: string;
  title: string;
  severity: "critical" | "high" | "medium" | "low" | "info";
  technique_id: string | null;
  tactic: string | null;
  description: string;
  evidence: string[];
  recommendation: string;
}

export interface IOC {
  ioc_type: string;
  value: string;
  context: string;
}

export interface TimelineEntry {
  step_id: string;
  name: string;
  technique_id: string;
  tactic: string;
  host: string;
  status: StepStatus;
  started_at: string | null;
  finished_at: string | null;
}

export interface NavigatorTechnique {
  techniqueID: string;
  score: number;
  comment: string;
  enabled: boolean;
  metadata: { name: string; value: string }[];
}

export interface NavigatorLayer {
  name: string;
  domain: string;
  description: string;
  techniques: NavigatorTechnique[];
  gradient: { colors: string[]; minValue: number; maxValue: number };
  legendItems: { label: string; color: string }[];
}

export interface CampaignReport {
  report_id: string;
  run_id: string;
  scenario_name: string;
  generated_at: string;
  disclaimer: string;
  scorecard: ScorecardRow[];
  attack_coverage_pct: number;
  detection_coverage_pct: number;
  mean_mttd_seconds: number | null;
  findings: Finding[];
  gap_findings: Finding[];
  iocs: IOC[];
  recommendations: string[];
  navigator_layer: NavigatorLayer;
  timeline: TimelineEntry[];
  attack_paths: GraphAnalyzeResult[];
}

export type EngineStatus = Record<string, boolean>;

export interface LabStatus {
  vagrant_available: boolean;
  terraform_available: boolean;
  vagrant_dir_exists: boolean;
  terraform_dir_exists: boolean;
  vagrant_status?: string;
}
