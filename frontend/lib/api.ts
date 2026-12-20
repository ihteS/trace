import {
  datasetListSchema, datasetSchema, investigationListSchema, investigationResultsSchema,
  investigationSchema, profileSchema, reportSchema,
} from "./schemas";

const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request(path: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch(`${baseUrl}/api/v1${path}`, { ...init, cache: "no-store" })
    .catch(() => { throw new Error("Cannot reach the TRACE API. Check that it is running on port 8000."); });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `API request failed (${response.status})`);
  }
  return response.json();
}

export const api = {
  datasets: async () => datasetListSchema.parse(await request("/datasets")),
  dataset: async (id: string) => datasetSchema.parse(await request(`/datasets/${encodeURIComponent(id)}`)),
  profile: async (id: string) => profileSchema.parse(await request(`/datasets/${encodeURIComponent(id)}/profile`)),
  upload: async (file: File) => {
    const body = new FormData();
    body.append("file", file);
    return datasetSchema.parse(await request("/datasets/upload", { method: "POST", body }));
  },
  investigate: async (dataset_id: string, question: string) => investigationSchema.parse(
    await request("/investigations", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dataset_id, question }),
    })
  ),
  investigations: async () => investigationListSchema.parse(await request("/investigations")),
  investigation: async (id: string) => investigationSchema.parse(await request(`/investigations/${encodeURIComponent(id)}`)),
  results: async (id: string) => investigationResultsSchema.parse(await request(`/investigations/${encodeURIComponent(id)}/results`)),
  report: async (id: string) => reportSchema.parse(await request(`/reports/${encodeURIComponent(id)}`)),
};
