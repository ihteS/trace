"use client";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { UploadForm } from "@/components/datasets/upload-form";
import { DatasetList } from "@/components/datasets/dataset-list";
import { Panel } from "@/components/ui/panel";

export default function DatasetsPage() {
  const { data, error } = useQuery({ queryKey: ["datasets"], queryFn: api.datasets });
  return <>
    <div className="page-heading"><div><p className="eyebrow">DATA LIBRARY</p><h1>Datasets</h1>
      <p>Upload a file or open an existing dataset to ask a question.</p></div>
      <Link href="/local" className="button secondary">Use a local folder without uploading →</Link></div>
    <div className="dashboard-grid">
      <Panel title="Upload dataset"><UploadForm/></Panel>
      <Panel title="Your datasets">
        {error ? <p role="alert" className="error">{error.message}</p> :
          data ? <DatasetList items={data.items}/> : <p className="muted">Loading datasets…</p>}
      </Panel>
    </div>
  </>;
}
