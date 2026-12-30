"use client";
import Link from "next/link";
import { useState } from "react";
import { Panel } from "@/components/ui/panel";
import { EmptyState } from "@/components/ui/empty-state";
import { History } from "@/components/investigation/history";
import { useWorkspace } from "@/hooks/use-workspace";

export default function InvestigationsPage() {
  const [query, setQuery] = useState("");
  const { datasets, history, loading, error } = useWorkspace();
  const results = history.filter(item => item.user_query.toLowerCase().includes(query.toLowerCase().trim()));
  return <>
    <div className="page-heading">
      <div><p className="eyebrow">RESEARCH HISTORY</p><h1>Investigations</h1>
        <p>Open a saved question to continue its conversation or review the evidence.</p></div>
      <Link className="button primary" href="/datasets">Choose a dataset</Link>
    </div>
    <Panel title="Investigation history">
      {error ? <p className="error" role="alert">{error.message}</p> : loading ? <p className="muted">Loading investigations…</p> :
        history.length ? <>
          <div className="filter-row"><input aria-label="Search investigations" placeholder="Search questions"
            value={query} onChange={event => setQuery(event.target.value)}/></div>
          {results.length ? <History items={results} datasets={datasets}/> : <p className="muted">No matching questions.</p>}
        </> : <EmptyState title="No investigations yet" description="Choose a dataset and ask your first question."/>}
    </Panel>
  </>;
}
