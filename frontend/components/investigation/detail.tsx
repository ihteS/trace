"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Panel } from "@/components/ui/panel";
import { Status } from "@/components/ui/status";
import type { InvestigationResults } from "@/lib/schemas";
import { Charts, measureLabel } from "./charts";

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
          <th>Measure</th><th>Value</th>
          <th>Rows</th><th>Missing</th>{analysis && <th>Example records</th>}
        </tr></thead>
        <tbody>{evidence.map(entry => <tr key={entry.id} id={`evidence-${entry.id}`}>
          <td>{entry.id}</td>{group && <td>{entry.group_value || "(blank)"}</td>}
          <td>{measureLabel(entry)}</td><td>{entry.value}</td><td>{entry.rows.toLocaleString()}</td>
          <td>{entry.column ? entry.missing.toLocaleString() : "—"}</td>
          {analysis && <td>{entry.record_numbers.join(", ") || "—"}</td>}
        </tr>)}</tbody>
      </table>
    </div>
    {analysis && <p className="muted">
      {group && `Groups are ranked by ${measureLabel(first)}, ${analysis.plan.direction === "asc" ? "lowest" : "highest"} first. `}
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
  return <>
    <div className="page-heading">
      <div><Link href="/investigations" className="text-link">← Investigations</Link>
        <h1>{item.user_query}</h1><p>{new Date(item.created_at).toLocaleString()}</p></div>
      <Link className="button primary" href={source}>Ask another question</Link>
    </div>
    <Results results={results} source={source}/>
  </>;
}

/** Shared presentation for persisted server and browser evidence. */
export function Results({ results, source }: { results: InvestigationResults; source?: string }) {
  const { analysis, evidence } = results;
  const plan = analysis?.plan;
  const labels = evidence.filter((entry, i) => i === 0 || entry.measure_index !== evidence[i - 1].measure_index);
  return <div className="stack">
      <div className="detail-grid">
        <Panel title="Answer" action={<Status value={results.status}/>}>
          {results.findings.length ? results.findings.map(finding =>
            <div key={finding.evidence_ids[0]} className="answer-item">
              <p className="answer">{finding.claim}</p>
              <a className="text-link" href={`#evidence-${finding.evidence_ids[0]}`}>Evidence · {finding.evidence_ids.length > 2
                ? `${finding.evidence_ids[0]} – ${finding.evidence_ids.at(-1)}` : finding.evidence_ids.join(", ")} ↓</a>
            </div>) : <p className="muted">No findings available.</p>}
        </Panel>
        <Panel title="How it was calculated">
          <dl className="evidence">
            <dt>Source</dt><dd>{source ? <Link className="text-link" href={source}>{evidence[0]?.source ?? "Dataset"} ↗</Link> : evidence[0]?.source}</dd>
            <dt>Measures</dt><dd>{labels.map(measureLabel).join(", ")}</dd>
            {plan?.group && <><dt>Grouped by</dt><dd>{plan.group}</dd></>}
            {plan && plan.filters.length > 0 && <>
              <dt>{plan.filters.length === 1 ? "Filter" : plan.filter_mode === "all" ? "All conditions" : "Any condition"}</dt>
              <dd className="method-filters">{plan.filters.map((filter, index) =>
                <span key={index}>{filter.column} {operators[filter.operator]} {filter.value}</span>)}</dd>
            </>}
            {analysis && <><dt>Matching rows</dt><dd>{analysis.matched_rows.toLocaleString()} of {analysis.dataset_rows.toLocaleString()}</dd>
              <dt>Question interpreted by</dt><dd>{plan?.planner === "Direct" ? "Exact match" :
                plan?.planner === "Structured" ? "Column and filter matching" : plan?.planner}</dd></>}
          </dl>
          {analysis && <details className="muted mt-4"><summary>Source file SHA-256</summary><code>{analysis.sha256}</code></details>}
        </Panel>
      </div>
      <Charts results={results}/>
      <Panel title="Numerical evidence"><EvidenceTable results={results}/></Panel>
    </div>;
}
