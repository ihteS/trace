"use client";
import { useState } from "react";
import { ArrowDownWideNarrow, BarChart3 } from "lucide-react";
import type { InvestigationResults } from "@/lib/schemas";
import { Panel } from "@/components/ui/panel";

type Entry = InvestigationResults["evidence"][number];
type Bar = { label: string; entry?: Entry };

export function measureLabel(entry: Entry) {
  return entry.column ? `${entry.metric} · ${entry.column}` : entry.metric;
}

function Bars({ bars, title }: { bars: Bar[]; title: string }) {
  const values = bars.map(bar => Number(bar.entry?.value ?? 0));
  const min = Math.min(0, ...values);
  const max = Math.max(0, ...values);
  const scale = max - min || 1;
  const zero = -100 * min / scale;
  return <figure className="series">
    <figcaption>{title}</figcaption>
    {bars.map(({label, entry}, index) => {
      const value = values[index];
      const width = Math.abs(value) / scale * 100;
      return <a className="bar-row" key={entry?.id ?? `empty-${index}`} href={entry && `#evidence-${entry.id}`}
        title={entry ? `${label} · ${entry.value} · ${entry.id} · ${entry.rows} rows` : "No nonempty values"}
        aria-label={`${label}, ${entry ? entry.value + ", evidence " + entry.id : "no data"}`}>
        <span className="bar-label">{label}</span>
        <span className="bar-track" aria-hidden="true">
          <span className="baseline" style={{ left: `${zero}%` }}/>
          {entry && <span className={value < 0 ? "bar-mark negative" : "bar-mark"}
            style={{ left: `${value < 0 ? zero - width : zero}%`, width: `${width}%` }}/>}
        </span>
        <span className="bar-value">{entry?.value ?? "—"}</span>
      </a>;
    })}
  </figure>;
}

export function Charts({ results }: { results: InvestigationResults }) {
  const [sort, setSort] = useState(0);
  const { evidence, analysis, visualizations } = results;
  const byId = new Map(evidence.map(entry => [entry.id, entry]));
  const series = visualizations.map(chart => chart.evidence_ids.flatMap(id => byId.get(id) ?? []));
  if (!analysis || !series.length || series.some(items => !items.length)) return null;
  const { plan, matched_rows: matched, dataset_rows: total } = analysis;
  if (visualizations[0].kind === "coverage") {
    const percent = matched / total * 100;
    return <Panel title="Filter coverage">
      <div className="coverage" role="img" aria-label={`${matched} of ${total} rows match`}>
        <span style={{width: `${percent}%`}}/>
      </div>
      <div className="coverage-labels"><span>{matched.toLocaleString()} matched</span><span>{(total - matched).toLocaleString()} excluded</span></div>
    </Panel>;
  }
  const grouped = Boolean(plan.group);
  const sortIndex = sort < series.length ? sort : 0;
  const order = new Map(series[sortIndex].map(entry => [entry.group_value, Number(entry.value)]));
  const labels = series[0].map(entry => entry.group_value);
  if (sortIndex) labels.sort((a,b) => {
    const left = order.get(a), right = order.get(b);
    if (left === undefined) return right === undefined ? 0 : 1;
    if (right === undefined) return -1;
    return (left - right) * (plan.direction === "asc" ? 1 : -1);
  });
  return <Panel title={grouped ? `Comparison by ${plan.group}` : "Metric comparison"}
    action={grouped && series.length > 1 ?
      <label className="chart-sort"><ArrowDownWideNarrow size={16}/>
        <select aria-label="Sort displayed groups by" value={sortIndex} onChange={event => setSort(Number(event.target.value))}>
          {series.map((items,index) => <option key={items[0].id} value={index}>{measureLabel(items[0])}</option>)}
        </select>
      </label> : <BarChart3 size={18} color="var(--accent)"/>}>
    <div className="chart-grid">
      {series.map(items => {
        const groups = new Map(items.map(entry => [entry.group_value, entry]));
        const bars = grouped
          ? labels.map(label => ({label: label || "(blank)", entry: groups.get(label)}))
          : items.map(entry => ({label: measureLabel(entry), entry}));
        return <Bars key={items[0].id} bars={bars} title={grouped ? measureLabel(items[0]) : "Measured values"}/>;
      })}
    </div>
    <p className="chart-note muted">
      {grouped && `Showing ${labels.length} of ${analysis.group_count.toLocaleString()} groups. ${series.length > 1 ? "Each chart uses its own scale. " : ""}`}
      {grouped && series.length > 1 && "A dash means no measured value. "}
      Select a bar to inspect its evidence.
    </p>
  </Panel>;
}
