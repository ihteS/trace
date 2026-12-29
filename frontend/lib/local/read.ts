import { maxBytes, type Batch, type Input, type Loaded, type Source } from "./types";

/** Hash the same bounded snapshot that will be transferred to the worker. */
export async function fingerprint(file: File, signal: AbortSignal) {
  signal.throwIfAborted();
  if (file.size > maxBytes) throw new Error("Choose a file up to 25 MB.");
  const bytes = await file.arrayBuffer();
  signal.throwIfAborted();
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  signal.throwIfAborted();
  const sha256 = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
  return { bytes, sha256, filename: file.name };
}

/** Parse once per file and isolate failures between questions. */
export function calculateBatch(input: Input, signal: AbortSignal) {
  signal.throwIfAborted();
  const worker = new Worker(new URL("./worker.ts", import.meta.url));
  let timeout: ReturnType<typeof setTimeout>;
  let cancel: () => void;
  return new Promise<Batch>((resolve, reject) => {
    cancel = () => reject(new DOMException("Cancelled", "AbortError"));
    signal.addEventListener("abort", cancel);
    timeout = setTimeout(() => reject(new Error("Calculation timed out. Try a smaller file.")), 45000);
    worker.onerror = () => reject(new Error("The local reader failed. Reload TRACE and try again."));
    worker.onmessage = ({ data }: MessageEvent<Batch | { error: string }>) => {
      if ("error" in data) reject(new Error(data.error));
      else resolve(data);
    };
    worker.postMessage(input, [input.bytes]);
  }).finally(() => {
    clearTimeout(timeout);
    signal.removeEventListener("abort", cancel);
    worker.terminate();
  });
}

/** Read a profile and optionally answer a single manual question. */
export async function readLocal(source: Source, signal: AbortSignal, question?: string): Promise<Loaded> {
  const input = await fingerprint(await source.read(), signal);
  const { profile, answers } = await calculateBatch({ ...input, questions: question ? [question] : [] }, signal);
  const answer = answers[0];
  if (answer && "error" in answer) throw new Error(answer.error);
  return { profile, results: answer?.results };
}
