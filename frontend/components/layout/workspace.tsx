"use client";
import { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Sidebar } from "./sidebar";

export function Workspace({ children }: { children: React.ReactNode }) {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: { retry: false } } }));
  return <QueryClientProvider client={client}>
    <div className="app-shell"><Sidebar/>
      <main className="main">
        <div className="topbar"><span>Workspace / TRACE</span><span className="topbar-right"><span className="live-dot"/>Local workspace</span></div>
        <div className="content">{children}</div>
      </main>
    </div>
  </QueryClientProvider>;
}
