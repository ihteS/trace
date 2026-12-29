import { openDB, type DBSchema } from "idb";
import type { Saved, Source } from "./types";

export type Connection = { id: string; folder: FileSystemDirectoryHandle; history: Saved[]; revision?: string };
interface LocalDB extends DBSchema {
  workspace: { key: string; value: Connection };
}

function database() {
  return openDB<LocalDB>("trace-local", 1, {
    upgrade(db) { db.createObjectStore("workspace"); },
  });
}

/** Load a read handle without prompting for permission on page load. */
export async function recall() {
  const db = await database();
  try { return await db.get("workspace", "current"); }
  finally { db.close(); }
}

/** Commit a refresh only if this tab still has the latest saved questions. */
export async function persistRefresh(connection: Connection, history: Saved[], signal: AbortSignal) {
  return edit(connection, current => {
    signal.throwIfAborted();
    if (connection.revision !== current.revision) throw new Error("History changed. Checking again shortly.");
    return history;
  });
}

/** Append a manual run or forget the folder and all local evidence. */
export async function save(connection: Connection, run?: Saved) {
  return edit(connection, run ? current => [run, ...current.history].slice(0, 20) : undefined);
}

async function edit(connection: Connection, update?: (current: Connection) => Saved[]) {
  const db = await database();
  try {
    const tx = db.transaction("workspace", "readwrite");
    const current = await tx.store.get("current");
    if (current?.id !== connection.id) throw new Error("Folder changed in another tab. Reload this page.");
    if (update) {
      const next = { ...current, history: update(current), revision: crypto.randomUUID() };
      await tx.store.put(next, "current");
      await tx.done;
      return next;
    }
    await tx.store.delete("current");
    await tx.done;
  } finally { db.close(); }
}

/** Remember the selected directory handle, never its file contents. */
export async function connect() {
  const folder = await window.showDirectoryPicker({ mode: "read", id: "trace-data" });
  const connection: Connection = { id: crypto.randomUUID(), folder, history: [] };
  const db = await database();
  try { await db.add("workspace", connection, "current"); }
  finally { db.close(); }
  return connection;
}

/** List supported files at the folder root. Open fresh bytes only on selection or rerun. */
export async function listSources(folder: FileSystemDirectoryHandle): Promise<Source[]> {
  const sources: Source[] = [];
  for await (const entry of folder.values()) {
    if (entry.kind !== "file" || !/\.(?:csv|xlsx?)$/i.test(entry.name) || entry.name.startsWith("~$")) continue;
    if (sources.length >= 1000) throw new Error("Choose a folder with at most 1,000 supported files.");
    const path = entry.name;
    sources.push({ path, read: async () => (await folder.getFileHandle(path)).getFile() });
  }
  return sources.sort((a,b) => a.path.localeCompare(b.path));
}
