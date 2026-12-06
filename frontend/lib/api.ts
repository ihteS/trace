import { datasetListSchema, datasetSchema, investigationResultsSchema, investigationSchema, reportSchema } from "./schemas";

const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request(path: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch(`${baseUrl}/api/v1${path}`, { ...init, cache: "no-store" });
  if (!response.ok) throw new Error(`API request failed (${response.status})`);
  return response.json();
}

export const api = {
  datasets: async () => datasetListSchema.parse(await request("/datasets")),
  dataset: async (id: string) => datasetSchema.parse(await request(`/datasets/${encodeURIComponent(id)}`)),
  upload: async (file: File) => { const body = new FormData(); body.append("file", file); return datasetSchema.parse(await request("/datasets/upload", { method: "POST", body })); },
  investigation: async (id: string) => investigationSchema.parse(await request(`/investigations/${encodeURIComponent(id)}`)),
  results: async (id: string) => investigationResultsSchema.parse(await request(`/investigations/${encodeURIComponent(id)}/results`)),
  report: async (id: string) => reportSchema.parse(await request(`/reports/${encodeURIComponent(id)}`)),
};
