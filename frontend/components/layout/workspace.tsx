"use client";
import { useEffect, useState } from "react";
import { api, hosted } from "@/lib/api";
import { Unlock } from "./unlock";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Sidebar } from "./sidebar";

export function Workspace({ children }: { children: React.ReactNode }) {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: { retry: false } } }));
  const [open, setOpen] = useState<boolean | null>(hosted ? null : true);
  useEffect(() => {
    if (!hosted) return;
    const lock = () => { client.clear(); setOpen(false); };
    window.addEventListener("trace-lock", lock);
    void api.checkSession().then(() => setOpen(true), lock);
    return () => window.removeEventListener("trace-lock", lock);
  }, [client]);
  if (open === null) return <main className="grid min-h-screen place-items-center muted">Opening TRACE…</main>;
  if (!open) return <Unlock onUnlock={() => setOpen(true)}/>;
  return <QueryClientProvider client={client}>
    <div className="app-shell"><Sidebar/>
      <main className="main">
        <div className="topbar"><span>Workspace / TRACE</span><span className="topbar-right"><span className="live-dot"/>
          {hosted ? <button onClick={async () => {
            try { await api.lock(); client.clear(); setOpen(false); }
            catch { window.alert("Sign out failed. Check your connection and retry."); }
          }}>Sign out</button> : "Local workspace"}</span></div>
        <div className="content">{children}</div>
      </main>
    </div>
  </QueryClientProvider>;
}
