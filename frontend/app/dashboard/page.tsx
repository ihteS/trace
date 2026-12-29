"use client";
import Link from "next/link";
import { FolderOpen, Upload } from "lucide-react";
import { StatCard } from "@/components/dashboard/stat-card";
import { Panel } from "@/components/ui/panel";
import { EmptyState } from "@/components/ui/empty-state";
import { DatasetList } from "@/components/datasets/dataset-list";
import { History } from "@/components/investigation/history";
import { useWorkspace } from "@/hooks/use-workspace";

export default function DashboardPage() {
  const { datasets, history, loading, error } = useWorkspace();
  const ready = datasets.filter(item => item.profiling_status === "complete");
  const rows = ready.reduce((sum, item) => sum + (item.row_count ?? 0), 0);

  return <>
    <div className="page-heading">
      <div><p className="eyebrow">OVERVIEW</p><h1>Data workspace</h1>
        <p>Ask about your data in plain English and review the source records behind each answer.</p></div>
      <div className="flex flex-wrap gap-2">
        <Link href="/local" className="button secondary"><FolderOpen size={15}/>Local folder</Link>
        <Link href="/datasets" className="button primary"><Upload size={15}/>Upload dataset</Link>
      </div>
    </div>
    {error ? <p role="alert" className="error">{error.message}</p> : loading ? <p className="muted">Loading workspace…</p> : <>
      <div className="stats">
        <StatCard label="Datasets" value={datasets.length.toLocaleString()} note={`${ready.length} ready to investigate`}/>
        <StatCard label="Rows profiled" value={rows.toLocaleString()} note="Across all completed profiles"/>
        <StatCard label="Investigations" value={history.length.toLocaleString()} note="Saved in this workspace"/>
      </div>
      <div className="dashboard-grid">
        <Panel title="Recent datasets" action={<Link href="/datasets" className="text-link">All datasets →</Link>}>
          <DatasetList items={datasets.slice(0, 5)}/>
        </Panel>
        <Panel title="Recent investigations" action={<Link href="/investigations" className="text-link">View all →</Link>}>
          {history.length ? <History items={history.slice(0, 5)} datasets={datasets}/> :
            <EmptyState title="No investigations yet" description="Open a dataset to check totals, averages and missing values."/>}
        </Panel>
      </div>
    </>}
  </>;
}
