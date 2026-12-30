import {
  conversationSchema, datasetListSchema, datasetSchema, investigationListSchema, investigationResultsSchema,
  investigationSchema, profileSchema, reportSchema,
} from "./schemas";

export const hosted = process.env.NEXT_PUBLIC_TRACE_HOSTED === "1";
const baseUrl = hosted ? "" : process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request(path: string, init?: RequestInit): Promise<unknown> {
  const headers = new Headers(init?.headers);
  if (hosted) headers.set("X-Trace-Request", "1");
  const response = await fetch(`${baseUrl}/api/v1${path}`, { ...init, headers, cache: "no-store", redirect: "error" })
    .catch(() => { throw new Error(hosted ? "Cannot reach TRACE. Please retry." : "Cannot reach the TRACE API. Check that it is running on port 8000."); });
  if (!response.ok) {
    if (hosted && response.status === 401) window.dispatchEvent(new Event("trace-lock"));
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `API request failed (${response.status})`);
  }
  return response.json();
}

export const api = {
  checkSession: () => request("/health"),
  unlock: (key: string) => {
    if (!hosted) throw new Error("Owner access is only available on the hosted site.");
    return request("/session", { method: "POST", headers: { "X-Trace-Key": key } });
  },
  lock: () => request("/session", { method: "DELETE" }),
  datasets: async () => datasetListSchema.parse(await request("/datasets")),
  dataset: async (id: string) => datasetSchema.parse(await request(`/datasets/${encodeURIComponent(id)}`)),
  profile: async (id: string) => profileSchema.parse(await request(`/datasets/${encodeURIComponent(id)}/profile`)),
  upload: async (file: File) => {
    if (hosted && file.size > 4_000_000) throw new Error("Choose a file up to 4 MB.");
    const body = new FormData();
    body.append("file", file);
    return datasetSchema.parse(await request("/datasets/upload", { method: "POST", body }));
  },
  investigate: async (dataset_id: string, question: string, parent_id?: string) => investigationSchema.parse(
    await request("/investigations", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dataset_id, question, parent_id }),
    })
  ),
  conversation: async (id: string) => conversationSchema.parse(
    await request(`/investigations/${encodeURIComponent(id)}/conversation`)
  ),
  investigations: async () => investigationListSchema.parse(await request("/investigations")),
  investigation: async (id: string) => investigationSchema.parse(await request(`/investigations/${encodeURIComponent(id)}`)),
  results: async (id: string) => investigationResultsSchema.parse(await request(`/investigations/${encodeURIComponent(id)}/results`)),
  report: async (id: string) => reportSchema.parse(await request(`/reports/${encodeURIComponent(id)}`)),
};
