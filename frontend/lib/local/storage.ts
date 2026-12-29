import { openDB, type DBSchema } from "idb";
import type { Saved, Source } from "./types";

export type Connection = { id: string; folder: FileSystemDirectoryHandle; history: Saved[] };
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

/** Refuse stale writes if another tab disconnected or replaced this folder. */
export async function save(connection: Connection, run?: Saved) {
  const db = await database();
  try {
    const tx = db.transaction("workspace", "readwrite");
    const current = await tx.store.get("current");
    if (current?.id !== connection.id) throw new Error("Folder changed in another tab. Reload this page.");
    if (run && current) {
      const next = { ...current, history: [run, ...current.history].slice(0, 20) };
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
