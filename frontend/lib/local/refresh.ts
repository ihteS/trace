import { calculateBatch, fingerprint } from "./read";
import type { Profile, Saved, Source } from "./types";

type Check = { stamp: string; checked: number };
export type Checks = Map<string, Check>;

function stamp(file: File) {
  return file.size + "/" + file.lastModified;
}

/** Recheck tracked files sequentially. Parse only new content and never drop good evidence. */
export async function refreshFiles(history: Saved[], sources: Source[], selected: string,
  previous: Checks, signal: AbortSignal, profileHash?: string) {
  const checks: Checks = new Map();
  const replacements = new Map<Saved, Saved>();
  const files = new Map(sources.map(source => [source.path, source]));
  const paths = new Set(history.map(run => run.path));
  if (selected) paths.add(selected);
  let profile: Profile | null | undefined;
  const mark = (run: Saved, refreshError?: string) => {
    if (run.refreshError !== refreshError) replacements.set(run, { ...run, refreshError });
  };

  for (const path of paths) {
    signal.throwIfAborted();
    const runs = history.filter(run => run.path === path);
    const source = files.get(path);
    if (!source) {
      runs.forEach(run => mark(run, "File missing or renamed."));
      if (path === selected) profile = null;
      continue;
    }
    try {
      const file = await source.read();
      const last = previous.get(path);
      const now = Date.now();
      // A periodic digest also catches replacements that preserve size and timestamp.
      if (last && last.stamp === stamp(file) && now - last.checked < 60_000) {
        checks.set(path, last);
        continue;
      }
      const input = await fingerprint(file, signal);
      // Back off on malformed workbooks until another edit or the periodic digest check.
      checks.set(path, { stamp: stamp(file), checked: now });
      const changed = runs.filter(run => run.results.analysis?.sha256 !== input.sha256);
      const needsProfile = selected === path && profileHash !== input.sha256;
      if (changed.length || needsProfile) {
        const batch = await calculateBatch({ ...input, questions: changed.map(run => run.question) }, signal);
        signal.throwIfAborted();
        if (stamp(await source.read()) !== stamp(file)) throw new Error("File changed during refresh. Retrying…");
        if (selected === path) profile = batch.profile;
        changed.forEach((run, index) => {
          const answer = batch.answers[index];
          if ("error" in answer) return mark(run, answer.error);
          replacements.set(run, {
            ...run, refreshed: true, refreshError: undefined, time: Date.now(),
            results: { ...answer.results, investigation_id: run.results.investigation_id },
          });
        });
      }
      for (const run of runs) {
        if (run.results.analysis?.sha256 === input.sha256) mark(run);
      }
    } catch (error) {
      signal.throwIfAborted();
      if (error instanceof DOMException && error.name === "NotAllowedError") throw error;
      const reason = error instanceof Error ? error.message : "Unable to read file.";
      runs.forEach(run => mark(run, reason));
      if (path === selected) profile = null;
    }
  }
  signal.throwIfAborted();
  return { checks, profile, history: replacements.size ? history.map(run => replacements.get(run) ?? run) : history };
}
