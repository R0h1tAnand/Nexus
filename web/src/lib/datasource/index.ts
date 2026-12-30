import { demoDataSource } from "./demo";
import { liveDataSource } from "./live";
import type { NexusDataSource } from "./types";

// The single switch point: NEXT_PUBLIC_NEXUS_MODE picks `live` (FastAPI) or
// `demo` (static fixture JSON, used by the public Vercel deployment).
// Every dashboard page imports `dataSource` from here and never imports
// `./live` or `./demo` directly, so the UI is identical in both modes.
export const nexusMode: "live" | "demo" = process.env.NEXT_PUBLIC_NEXUS_MODE === "live" ? "live" : "demo";

export const dataSource: NexusDataSource = nexusMode === "live" ? liveDataSource : demoDataSource;

export type { NexusDataSource } from "./types";
