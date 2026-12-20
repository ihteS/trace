"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Panel } from "@/components/ui/panel";
import { Status } from "@/components/ui/status";
import type { InvestigationResults } from "@/lib/schemas";

const operators = { eq: "=", ne: "≠", gt: ">", ge: "≥", lt: "<", le: "≤" };

export function EvidenceTable({ results }: { results: InvestigationResults }) {
  const { analysis, evidence } = results;
  const group = analysis?.plan.group;
  const first = evidence[0];
  if (!first) return <p className="muted">No measurements available.</p>;
  return <>
    <div className="table-scroll">
      <table>
        <thead><tr>
          <th>Evidence</th>{group && <th>{group}</th>}
          <th>{first.metric}{first.column && ` · ${first.column}`}</th>
          <th>Rows</th>{first.column && <th>Missing</th>}{analysis && <th>Example records</th>}
        </tr></thead>
        <tbody>{evidence.map(entry => <tr key={entry.id}>
          <td>{entry.id}</td>{group && <td>{entry.group_value || "(blank)"}</td>}
          <td>{entry.value}</td><td>{entry.rows.toLocaleString()}</td>
          {first.column && <td>{entry.missing.toLocaleString()}</td>}
          {analysis && <td>{entry.record_numbers.join(", ") || "—"}</td>}
        </tr>)}</tbody>
      </table>
    </div>
    {analysis && <p className="muted">
      {group && `Showing ${evidence.length} of ${analysis.group_count.toLocaleString()} measured groups, ${analysis.plan.direction === "asc" ? "lowest" : "highest"} first. `}
      Record numbers start at 1 after the header and skip fully blank rows. Up to three examples are shown per result.
    </p>}
  </>;
}

export function InvestigationDetail({ id }: { id: string }) {
  const { data, error } = useQuery({
    queryKey: ["investigation", id], queryFn: () => Promise.all([api.investigation(id), api.results(id)]),
  });
  if (error) return <p role="alert" className="error">{error.message}</p>;
  if (!data) return <p className="muted">Loading investigation…</p>;
  const [item, results] = data;
  const source = `/datasets/${item.dataset_id}`;
  const { analysis, evidence } = results;
  const plan = analysis?.plan;
  const filter = plan?.condition;
  return <>
    <div className="page-heading">
      <div><Link href="/investigations" className="text-link">← Investigations</Link>
        <h1>{item.user_query}</h1><p>{new Date(item.created_at).toLocaleString()}</p></div>
      <Link className="button primary" href={source}>Ask another question</Link>
    </div>
    <div className="stack">
      <div className="detail-grid">
        <Panel title="Answer" action={<Status value={item.status}/>}>
          {results.findings.length ? results.findings.map(finding =>
            <div key={finding.claim}>
              <p className="answer">{finding.claim}</p>
              <p className="muted">Evidence · {finding.evidence_ids.length > 2
                ? `${finding.evidence_ids[0]} – ${finding.evidence_ids.at(-1)}` : finding.evidence_ids.join(", ")}</p>
            </div>) : <p className="muted">No findings available.</p>}
        </Panel>
        <Panel title="How it was calculated">
          <dl className="evidence">
            <dt>Source</dt><dd><Link className="text-link" href={source}>{evidence[0]?.source ?? "Dataset"} ↗</Link></dd>
            <dt>Measure</dt><dd>{evidence[0]?.metric} {evidence[0]?.column}</dd>
            {plan?.group && <><dt>Grouped by</dt><dd>{plan.group}</dd></>}
            {filter && <><dt>Filter</dt><dd>{filter.column} {operators[filter.operator]} {filter.value}</dd></>}
            {analysis && <><dt>Matching rows</dt><dd>{analysis.matched_rows.toLocaleString()} of {analysis.dataset_rows.toLocaleString()}</dd>
              <dt>Question interpreted by</dt><dd>{plan?.planner === "Direct" ? "Exact match" : plan?.planner}</dd></>}
          </dl>
          {analysis && <details className="muted mt-4"><summary>Source file SHA-256</summary><code>{analysis.sha256}</code></details>}
        </Panel>
      </div>
      <Panel title="Numerical evidence"><EvidenceTable results={results}/></Panel>
    </div>
  </>;
}
