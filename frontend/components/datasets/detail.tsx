"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Panel } from "@/components/ui/panel";
import { QuestionForm } from "@/components/investigation/question-form";
import { api } from "@/lib/api";
import type { Column } from "@/lib/schemas";

export function DatasetDetail({ id }: { id: string }) {
  const { data, error } = useQuery({
    queryKey: ["profile", id], queryFn: () => Promise.all([api.dataset(id), api.profile(id)]),
  });
  if (error) return <p role="alert" className="error">{error.message}</p>;
  if (!data) return <p className="muted">Loading profile…</p>;
  const [dataset, profile] = data;
  const columns = profile.schema_metadata?.columns;
  return <>
    <div className="page-heading"><div>
      <Link className="text-link" href="/datasets">← Datasets</Link>
      <h1>{dataset.original_filename}</h1>
      {columns && <p>{profile.row_count?.toLocaleString()} rows · {columns.length} columns · {dataset.file_format.toUpperCase()}</p>}
    </div></div>
    {columns ? <div className="stack">
      <Panel title="Ask a question"><QuestionForm id={id} columns={columns}/></Panel>
      <ColumnProfile columns={columns}/>
    </div> : <Link href="/datasets" className="text-link">Upload this file again to generate a profile →</Link>}
  </>;
}

export function ColumnProfile({columns}: {columns: Column[]}) {
  return <Panel title="Column profile">
        <div className="table-scroll"><table>
          <thead><tr>{["Column", "Type", "Missing", "Minimum", "Mean", "Maximum", "Total"].map(label => <th key={label}>{label}</th>)}</tr></thead>
          <tbody>{columns.map(column => <tr key={column.name}>
            <td>{column.name}</td><td>{column.dtype}</td><td>{column.missing.toLocaleString()}</td>
            <td>{column.minimum ?? "—"}</td><td>{column.mean ?? "—"}</td>
            <td>{column.maximum ?? "—"}</td><td>{column.total ?? "—"}</td>
          </tr>)}</tbody>
        </table></div>
        <p className="muted">Fully blank rows are skipped. Numeric calculations exclude empty cells. Means use up to 15 significant digits.</p>
      </Panel>;
}
