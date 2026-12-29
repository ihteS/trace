"use client";
import { useEffect, useRef, useState } from "react";
import { FolderOpen, RefreshCw, ShieldCheck } from "lucide-react";
import { Panel } from "@/components/ui/panel";
import { ColumnProfile } from "@/components/datasets/detail";
import { Results } from "@/components/investigation/detail";
import { suggestions } from "@/components/investigation/question-form";
import { connect, listSources, recall, save, type Connection } from "@/lib/local/storage";
import { readLocal } from "@/lib/local/read";
import { useFolderRefresh } from "@/hooks/use-folder-refresh";
import type { Profile, Saved, Source } from "@/lib/local/types";

function message(error: unknown) {
  if (error instanceof DOMException) {
    if (error.name === "AbortError") return "";
    if (error.name === "NotFoundError") return "File or folder unavailable. Refresh the list or reconnect the folder.";
    if (error.name === "NotAllowedError") return "Read access was denied. Check this site's folder permissions and retry.";
    return "Check folder access and allow browser storage, then try again.";
  }
  return error instanceof Error ? error.message : "Unable to open the local folder.";
}

/** Single-folder workspace. All file operations and history stay in this browser. */
export default function LocalPage() {
  const [connection, setConnection] = useState<Connection>();
  const [sources, setSources] = useState<Source[]>();
  const [path, setPath] = useState("");
  const [profile, setProfile] = useState<Profile>();
  const [question, setQuestion] = useState("");
  const [selectedId, setSelectedId] = useState<string>();
  const snapshot = connection?.history.find(run => run.results.investigation_id === selectedId);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("Checking browser…");
  const [supported, setSupported] = useState(false);
  const active = useRef<AbortController | null>(null);
  const notice = useFolderRefresh({
    id: !busy && sources ? connection?.id : undefined, selected: path, profile, setConnection, setSources, setProfile,
  });

  async function perform(label: string, work: (signal: AbortSignal) => Promise<void>) {
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setBusy(label);
    setError("");
    try { await work(controller.signal); }
    catch (err) { if (!controller.signal.aborted) setError(message(err)); }
    finally { if (!controller.signal.aborted) setBusy(""); }
  }

  async function refresh(current: Connection, signal: AbortSignal, prompt: boolean) {
    const folder = current.folder;
    setSources(undefined);
    const permission = prompt ? await folder.requestPermission({ mode: "read" })
      : await folder.queryPermission({ mode: "read" });
    if (permission !== "granted") {
      if (prompt) throw new DOMException("Permission denied", "NotAllowedError");
      return;
    }
    const files = await listSources(folder);
    if (!signal.aborted) setSources(files);
  }

  useEffect(() => {
    void perform("Checking folder…", async signal => {
      if (typeof window.showDirectoryPicker !== "function") return;
      setSupported(true);
      const stored = await recall();
      if (signal.aborted || !stored) return;
      setConnection(stored);
      await refresh(stored, signal, false);
    });
    return () => active.current?.abort();
  }, []);

  function select(name: string, run?: Saved) {
    setError("");
    setPath(name);
    setSelectedId(run?.results.investigation_id);
    setQuestion(run?.question ?? "");
    if (path !== name || !run) setProfile(undefined);
    if (run) return;
    const file = sources?.find(s => s.path === name);
    if (file) void perform("Reading file…", async signal => {
      const loaded = await readLocal(file, signal);
      if (!signal.aborted) setProfile(loaded.profile);
    });
  }

  const source = sources?.find(s => s.path === path);
  function investigate() {
    if (busy || !connection || !source || !question.trim()) return;
    void perform("Investigating locally…", async signal => {
      const { results, profile } = await readLocal(source, signal, question.trim());
      if (signal.aborted || !results) return;
      const run = { path, results, time: Date.now(), question: question.trim() };
      const updated = await save(connection, run);
      if (signal.aborted) return;
      setConnection(updated);
      setProfile(profile);
      setSelectedId(run.results.investigation_id);
    });
  }

  return <>
    <div className="page-heading"><div>
      <p className="eyebrow">ON THIS DEVICE</p>
      <h1>Local folder</h1>
      <p>Files, questions and results stay in this browser. No upload or hosted AI.</p>
    </div><ShieldCheck className="text-[var(--accent)] hidden sm:block" size={32}/></div>
    <div className="stack">
      {!connection ? <Panel title="Connect a folder">
        <p className="muted mb-4">Choose a folder containing CSV, XLSX or XLS files up to 25 MB each.
          TRACE lists files at the top level and automatically checks selected files and saved investigations for changes.</p>
        {supported ? <button className="button primary" disabled={!!busy}
          onClick={() => perform("Connecting…", async signal => {
            const current = await connect();
            if (signal.aborted) return;
            setConnection(current);
            await refresh(current, signal, false);
          })}><FolderOpen size={16}/>Choose folder</button>
          : !busy && <p className="text-sm">Open this page in desktop Chrome or Edge over HTTPS to connect a local folder.</p>}
        <p className="muted mt-4">Access is read-only. This browser remembers the folder and saves the last 20 questions
          with their answers and evidence, even after sign-out. Disconnect to clear them on a shared device.</p>
      </Panel> : <>
        <Panel title={connection.folder.name} action={<button className="text-link ml-3" disabled={!!busy}
          onClick={() => {
            if (!window.confirm("Forget this folder and delete its local investigation history? Your files will be unchanged.")) return;
            void perform("Disconnecting…", async () => {
              await save(connection);
              setConnection(undefined);
              setSources(undefined);
              select("");
            });
          }}>Disconnect</button>}>
          <div className="filter-row">
            {sources && <select className="flex-1 min-w-0 text-sm" aria-label="Local file" disabled={!!busy}
              value={source?.path ?? ""} onChange={event => select(event.target.value)}>
              <option value="">Choose a file ({sources.length})</option>
              {sources.map(s => <option key={s.path} value={s.path}>{s.path}</option>)}
            </select>}
            <button className="button secondary" disabled={!!busy}
              onClick={() => perform("Reading folder…", signal => refresh(connection, signal, true))}>
              <RefreshCw size={15}/>{sources ? "Refresh files" : "Allow read access"}</button>
          </div>
          <p className="muted">{!sources ? "Your browser may ask for permission again."
            : !sources.length ? "No CSV, XLSX or XLS files found directly inside this folder."
            : "Read-only · 25 MB per file · 100,000 rows · First worksheet only."}</p>
          {sources && !notice && <p className="muted mt-2">Auto-refresh checks for changes every 5 seconds while this page is visible and when you return.</p>}
        </Panel>
        {path && <Panel title={path}>
          {source ? <>
            {profile && <p className="muted mb-3">{profile.rowCount.toLocaleString()} rows · {profile.columns.length} columns</p>}
            <form className="question" onSubmit={event => { event.preventDefault(); investigate(); }}>
              <div className="filter-row">
                <textarea aria-label="Local question" rows={2} value={question} disabled={!!busy} spellCheck={false}
                  autoComplete="off" maxLength={4000} placeholder="Count rows" onChange={event => setQuestion(event.target.value)}
                  onKeyDown={event => {
                    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                      event.preventDefault(); investigate();
                    }
                  }}/>
                <button className="button primary" disabled={!!busy || !question.trim()}>
                  {snapshot?.question === question.trim() ? "Run again" : "Investigate locally"}</button>
              </div>
              {profile && <div className="suggestions">{suggestions(profile.columns).map(item =>
                <button key={item} type="button" disabled={!!busy} onClick={() => setQuestion(item)}>{item}</button>)}</div>}
              <p className="muted">Use exact column names. Compare up to four measures by one column.
                Add up to eight filters after “where” using either “and” or “or”.</p>
            </form>
          </> : <p className="muted">File unavailable. Restore read access or refresh files to run again.</p>}
        </Panel>}
      </>}
      {busy && <p role="status" className="muted">{busy}</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p className="error" role="alert">{notice}</p>}
      {snapshot && <div className="stack">
        <div className="break-words" aria-live="polite">
          {snapshot.refreshError && <p className="error">Showing the last successful result. {snapshot.refreshError}</p>}
          <p className="muted">{snapshot.refreshed ? "Auto-refreshed" : "Saved result"} · {new Date(snapshot.time).toLocaleString()}</p>
          <h2 className="text-lg">{snapshot.question}</h2></div>
        <Results key={snapshot.results.investigation_id} results={snapshot.results}/>
      </div>}
      {profile && <ColumnProfile columns={profile.columns}/>}
      {connection && <Panel title="Local history">
        <p className="muted mb-3">The last 20 investigations are saved here until you disconnect or clear browser data.</p>
        {connection.history.map(run => <button key={run.results.investigation_id} disabled={!!busy}
          className="list-row w-full text-left" onClick={() => select(run.path, run)}>
          <span className="row-main"><strong>{run.question}</strong>
            <small>{run.path} · {run.refreshError ? "Out of date" : run.refreshed ? "Auto-refreshed" : "Saved"} · {new Date(run.time).toLocaleString()}</small></span>
          <span className="text-link">View →</span>
        </button>)}
      </Panel>}
    </div>
  </>;
}
