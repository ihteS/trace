import type { Loaded, Source } from "./types";

/** Bound each calculation to a short-lived worker with no API client. */
export async function readLocal(source: Source, signal: AbortSignal, question?: string) {
  const file = await source.read();
  signal.throwIfAborted();
  const worker = new Worker(new URL("./worker.ts", import.meta.url));
  let timeout: ReturnType<typeof setTimeout>;
  let cancel: () => void;
  return new Promise<Loaded>((resolve, reject) => {
    cancel = () => reject(new DOMException("Cancelled", "AbortError"));
    signal.addEventListener("abort", cancel);
    timeout = setTimeout(() => reject(new Error("Calculation timed out. Try a smaller file.")), 45000);
    worker.onerror = () => reject(new Error("The local reader failed. Reload TRACE and try again."));
    worker.onmessage = ({ data }: MessageEvent<Loaded | { error: string }>) => {
      if ("error" in data) reject(new Error(data.error));
      else resolve(data);
    };
    worker.postMessage({ file, question });
  }).finally(() => {
    clearTimeout(timeout);
    signal.removeEventListener("abort", cancel);
    worker.terminate();
  });
}
