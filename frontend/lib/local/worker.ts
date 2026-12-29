import { analyze } from "./analyze";
import { table } from "./table";
import { maxBytes, type Loaded } from "./types";

self.onmessage = async ({ data }: MessageEvent<{ file: File; question?: string }>) => {
  try {
    const { file, question } = data;
    if (file.size > maxBytes) throw new Error("Choose a file up to 25 MB.");
    const bytes = await file.arrayBuffer();
    const digest = await crypto.subtle.digest("SHA-256", bytes);
    const sha256 = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
    const parsed = table(bytes, file.name);
    const profile = { columns: parsed.columns, rowCount: parsed.rows.length, sha256 };
    const results = question ? analyze(parsed, file.name, sha256, question) : undefined;
    self.postMessage({ profile, results } satisfies Loaded);
  } catch (error) {
    self.postMessage({ error: error instanceof Error ? error.message : "Unable to read the selected file." });
  }
};
