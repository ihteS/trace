import { useEffect, useRef, useState, type Dispatch, type SetStateAction } from "react";
import { refreshFiles, type Checks } from "@/lib/local/refresh";
import { listSources, persistRefresh, recall, type Connection } from "@/lib/local/storage";
import type { Profile, Source } from "@/lib/local/types";

type Setter<T> = Dispatch<SetStateAction<T | undefined>>;

type Watch = {
  id?: string;
  selected: string;
  profile?: Profile;
  setConnection: Setter<Connection>;
  setSources: Setter<Source[]>;
  setProfile: Setter<Profile>;
};

/** Watch while visible, pause during foreground work and catch up on return. */
export function useFolderRefresh({ id, selected, profile, setConnection, setSources, setProfile }: Watch) {
  const [notice, setNotice] = useState("");
  const profileHash = useRef(profile?.sha256);
  useEffect(() => { profileHash.current = profile?.sha256; }, [profile]);
  useEffect(() => {
    setNotice("");
    if (!id) return;
    const controller = new AbortController();
    const { signal } = controller;
    let timer: ReturnType<typeof setTimeout>;
    let running = false;
    let checks: Checks = new Map();
    let revision: string | undefined;

    async function check() {
      if (running || document.hidden || signal.aborted) return;
      running = true;
      try {
        const current = await recall();
        signal.throwIfAborted();
        if (!current || current.id !== id) {
          setSources(undefined);
          setConnection(undefined);
          setProfile(undefined);
          setNotice("Folder changed in another tab. Reload this page.");
          return;
        }
        if (await current.folder.queryPermission({ mode: "read" }) !== "granted")
          throw new DOMException("Read access expired.", "NotAllowedError");
        const files = await listSources(current.folder);
        signal.throwIfAborted();
        setSources(old => old?.length === files.length && old.every((s,i) => s.path === files[i].path) ? old : files);
        if (current.revision !== revision) checks.clear();
        const result = await refreshFiles(current.history, files, selected, checks, signal, profileHash.current);
        const updated = result.history === current.history ? current : await persistRefresh(current, result.history, signal);
        signal.throwIfAborted();
        if (!updated) return;
        checks = result.checks;
        revision = updated.revision;
        setConnection(old => old?.revision === updated.revision ? old : updated);
        if (result.profile !== undefined) setProfile(result.profile ?? undefined);
        setNotice("");
      } catch (err) {
        if (signal.aborted) return;
        if (err instanceof DOMException && err.name === "NotAllowedError") {
          setSources(undefined);
          setProfile(undefined);
        } else {
          setNotice("Auto-refresh paused. " + (err instanceof Error ? err.message : "Cannot check folder."));
        }
      } finally {
        running = false;
        if (!signal.aborted && !document.hidden) timer = setTimeout(check, 5000);
      }
    }

    function resume() {
      clearTimeout(timer);
      checks.clear();
      void check();
    }
    document.addEventListener("visibilitychange", resume);
    window.addEventListener("focus", resume);
    void check();
    return () => {
      controller.abort();
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", resume);
      window.removeEventListener("focus", resume);
    };
  }, [id, selected, setConnection, setSources, setProfile]);
  return notice;
}
