import type { Column, InvestigationResults } from "../schemas";

export type Plan = NonNullable<InvestigationResults["analysis"]>["plan"];
export type Measure = Plan["measures"][number];
export type Condition = Plan["filters"][number];
export type Profile = { columns: Column[]; rowCount: number; sha256: string };
export type Loaded = { profile: Profile; results?: InvestigationResults };
export type Saved = {
  path: string; question: string; time: number; results: InvestigationResults;
  refreshError?: string; refreshed?: boolean;
};
export type Batch = {
  profile: Profile;
  answers: ({ results: InvestigationResults } | { error: string })[];
};
export type Input = { bytes: ArrayBuffer; sha256: string; filename: string; questions: string[] };
export type Source = { path: string; read: () => Promise<File> };
export const maxBytes = 25_000_000;
