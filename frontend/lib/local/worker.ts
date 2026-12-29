import { analyze } from "./analyze";
import { table } from "./table";
import type { Batch, Input } from "./types";

self.onmessage = ({ data }: MessageEvent<Input>) => {
  try {
    const { bytes, sha256, filename, questions } = data;
    const parsed = table(bytes, filename);
    const profile = { columns: parsed.columns, rowCount: parsed.rows.length, sha256 };
    const answers = questions.map(question => {
      try { return { results: analyze(parsed, filename, sha256, question) }; }
      catch (error) { return { error: error instanceof Error ? error.message : "Calculation failed." }; }
    });
    self.postMessage({ profile, answers } satisfies Batch);
  } catch (error) {
    self.postMessage({ error: error instanceof Error ? error.message : "Unable to read the selected file." });
  }
};
