// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import { analyze } from "@/lib/local/analyze";
import { table } from "@/lib/local/table";
import { calculateBatch, fingerprint } from "@/lib/local/read";
import { refreshFiles } from "@/lib/local/refresh";
import type { Input, Saved } from "@/lib/local/types";

vi.mock("@/lib/local/read", async importOriginal => {
  const read = await importOriginal<typeof import("@/lib/local/read")>();
  return { ...read, calculateBatch: vi.fn(async ({ bytes, filename, sha256, questions }: Input) => {
    const data = table(bytes, filename);
    return {
      profile: { columns: data.columns, rowCount: data.rows.length, sha256 },
      answers: questions.map(q => {
        try { return { results: analyze(data, filename, sha256, q) }; }
        catch { return { error: "Invalid question" }; }
      }),
    };
  }) };
});

const path = "a.csv";
const signal = new AbortController().signal;
const file = (text: string, lastModified = 100) => new File([text], path, { lastModified });
const source = (value: File) => ({ path, read: vi.fn(async () => value) });
async function saved(question = "total Sales"): Promise<Saved> {
  const { bytes, sha256 } = await fingerprint(file("Sales,Cost\n1,2"), signal);
  return { path, time: 1, question, results: analyze(table(bytes, path), path, sha256, question) };
}

afterEach(() => { vi.useRealTimers(); vi.clearAllMocks(); });

describe("local file refresh", () => {
  it("updates all affected questions together, preserves IDs and ignores untracked files", async () => {
    const history = [await saved(), await saved("total Cost")];
    const unused = { ...source(file("unread")), path: "other.csv" };
    const files = [source(file("Sales,Cost\n4,5")), unused];
    const refreshed = await refreshFiles(history, files, path, new Map(), signal);
    expect(refreshed.history.map(run => run.results.evidence[0].value)).toEqual(["4", "5"]);
    expect(refreshed.history.map(run => run.results.investigation_id)).toEqual(history.map(run => run.results.investigation_id));
    expect(refreshed.profile?.sha256).toBe(refreshed.history[0].results.analysis?.sha256);
    expect(unused.read).not.toHaveBeenCalled();
    const next = await refreshFiles(refreshed.history, files, path, refreshed.checks, signal);
    expect(next.history).toBe(refreshed.history);
    expect(calculateBatch).toHaveBeenCalledTimes(1);
  });

  it("does not recalculate on touch and periodically catches identical metadata replacements", async () => {
    vi.useFakeTimers();
    const history = [await saved()];
    const original = await refreshFiles(history, [source(file("Sales,Cost\n1,2"))], "", new Map(), signal);
    const touched = await refreshFiles(history, [source(file("Sales,Cost\n1,2", 200))], "", original.checks, signal);
    expect(touched.history).toBe(history);
    expect(calculateBatch).not.toHaveBeenCalled();
    vi.advanceTimersByTime(61_000);
    const next = await refreshFiles(history, [source(file("Sales,Cost\n9,2", 200))], "", touched.checks, signal);
    expect(next.history[0].results.evidence[0].value).toBe("9");
  });

  it("keeps good evidence for invalid questions and missing files then recovers", async () => {
    const first = await saved(), second = await saved("total Cost");
    const partial = await refreshFiles([first, second], [source(file("Sales\n8"))], path, new Map(), signal);
    expect(partial.history[0].results.evidence[0].value).toBe("8");
    expect(partial.history[1].results).toBe(second.results);
    expect(partial.history[1].refreshError).toBeTruthy();
    const missing = await refreshFiles(partial.history, [], path, partial.checks, signal);
    expect(missing.profile).toBeNull();
    expect(missing.history[0].refreshError).toMatch(/missing/);
    const restored = await refreshFiles(missing.history, [source(file("Sales,Cost\n1,2"))], path, missing.checks, signal);
    expect(restored.history.every(run => !run.refreshError)).toBe(true);
    expect(restored.history[1].results).toBe(second.results);
  });

  it("discards stale calculations and stops when disconnected", async () => {
    const current = await saved();
    const changing = source(file("Sales\n4"));
    changing.read.mockResolvedValueOnce(file("Sales\n3", 99));
    const result = await refreshFiles([current], [changing], path, new Map(), signal);
    expect(result.history[0].refreshError).toMatch(/during refresh/);
    expect(result.history[0].results).toBe(current.results);
    await expect(refreshFiles([current], [changing], path, new Map(), AbortSignal.abort())).rejects.toMatchObject({ name: "AbortError" });
  });
});
