import type { Column, InvestigationResults } from "../schemas";
import type { Condition, Measure } from "./types";
import { Exact, table } from "./table";
import { planQuestion } from "./plan";

const labels = {
  rows: "Row count", columns: "Column count", count: "Nonempty count", missing: "Missing",
  unique: "Distinct count", sum: "Total", mean: "Mean", min: "Minimum", max: "Maximum", median: "Median",
};

function date(value: string) {
  const parsed = Date.parse(value);
  if (!/^\d{4}-\d\d-\d\d$/.test(value) || !Number.isFinite(parsed) ||
      new Date(parsed).toISOString().slice(0, 10) !== value)
    throw new Error("Ordered text comparisons require valid YYYY-MM-DD dates.");
  return parsed;
}

function predicate({ column, operator, value }: Condition, columns: Column[]) {
  const offset = columns.findIndex(c => c.name === column);
  const numeric = columns[offset].dtype === "number";
  const equality = operator === "eq" || operator === "ne";
  const target = numeric ? new Exact(value) : equality ? value.toLowerCase() : date(value);
  return (row: string[]) => {
    const cell = row[offset];
    if (!cell) return false;
    const order = typeof target === "string" ? Number(cell.toLowerCase() !== target)
      : typeof target === "number" ? date(cell) - target : new Exact(cell).cmp(target);
    switch (operator) {
      case "eq": return order === 0;
      case "ne": return order !== 0;
      case "gt": return order > 0;
      case "ge": return order >= 0;
      case "lt": return order < 0;
      case "le": return order <= 0;
    }
  };
}

function aggregate(metric: Measure["metric"], values: string[], size: number, width: number, numeric: boolean) {
  switch (metric) {
    case "rows": return new Exact(size);
    case "columns": return new Exact(width);
    case "missing": return new Exact(size - values.length);
    case "count": return new Exact(values.length);
    case "unique": return new Exact(new Set(numeric ? values.map(v => new Exact(v).toString()) : values).size);
  }
  if (!values.length) return null;
  const numbers = values.map(v => new Exact(v));
  if (metric === "min") return numbers.reduce((a,b) => a.lt(b) ? a : b);
  if (metric === "max") return numbers.reduce((a,b) => a.gt(b) ? a : b);
  if (metric === "median") {
    numbers.sort((a,b) => a.cmp(b));
    const mid = Math.floor(numbers.length / 2);
    return numbers.length % 2 ? numbers[mid] : numbers[mid - 1].plus(numbers[mid]).div(2);
  }
  const sum = numbers.reduce((a,b) => a.plus(b));
  return metric === "mean" ? sum.div(numbers.length).toSignificantDigits(15, Exact.ROUND_HALF_EVEN) : sum;
}

/** Produce bounded, reproducible measurements from one immutable file snapshot. */
export function analyze({ columns, rows }: ReturnType<typeof table>, source: string, sha256: string,
  question: string): InvestigationResults {
  const plan = planQuestion(question, columns);
  const tests = plan.filters.map(condition => predicate(condition, columns));
  const groups = new Map<string | null, number[]>();
  const groupIndex = columns.findIndex(c => c.name === plan.group);
  let matched = 0;
  rows.forEach((row, index) => {
    if (tests.length && !(plan.filter_mode === "all" ? tests.every(f => f(row)) : tests.some(f => f(row)))) return;
    const key = row[groupIndex] ?? null;
    if (key && key.length > 512) throw new Error("Choose a grouping column with shorter labels.");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(index);
    matched++;
  });
  if (!matched) throw new Error("No records matched. Check the filter values and spelling.");

  const offsets = plan.measures.map(m => columns.findIndex(c => c.name === m.column));
  function measure(indices: number[], index: number) {
    const offset = offsets[index];
    const { metric } = plan.measures[index];
    const values: string[] = [], examples: number[] = [];
    for (const i of indices) {
      const cell = rows[i][offset] ?? "1";
      if (cell) values.push(cell);
      if (examples.length < 3 && Boolean(cell) !== (metric === "missing")) examples.push(i + 1);
    }
    const value = aggregate(metric, values, indices.length, columns.length, columns[offset]?.dtype === "number");
    return { value, missing: indices.length - values.length, record_numbers: examples };
  }
  const direction = plan.direction === "asc" ? 1 : -1;
  const ranked = Array.from(groups, ([key, indices]) => ({ key, indices, primary: measure(indices, 0) }))
    .filter(g => g.primary.value !== null)
    .sort((a,b) => direction * a.primary.value!.cmp(b.primary.value!));
  const evidence: InvestigationResults["evidence"] = [];
  const findings = plan.measures.map(({ metric, column }, index) => {
    const series: typeof evidence = [];
    for (const { key, indices, primary } of ranked.slice(0, plan.limit)) {
      const { value, missing, record_numbers } = index ? measure(indices, index) : primary;
      if (!value) continue;
      const entry = { id: "E" + (evidence.length + 1), source, column, metric: labels[metric],
        value: value.toString(), rows: indices.length, missing, measure_index: index, group_value: key, record_numbers };
      evidence.push(entry);
      series.push(entry);
    }
    if (!series.length) throw new Error("No measured values for " + (column ?? metric) + " in the selected rows.");
    const name = labels[metric] + (column ? " of " + column : "");
    let claim = name + " is " + series[0].value + ".";
    if (plan.group) {
      const best = series.reduce((a,b) => direction * new Exact(a.value).cmp(b.value) <= 0 ? a : b);
      const winners = series.filter(e => e.value === best.value).map(e => e.group_value || "(blank)");
      const scope = ranked.length < groups.size || ranked.length > plan.limit ? " among displayed groups" : "";
      claim = (direction === 1 ? "Lowest " : "Highest ") + labels[metric].toLowerCase() +
        (column ? " of " + column : "") + scope + " — " + winners.join(", ") + " (" + best.value + ")";
    }
    return { claim, evidence_ids: series.map(e => e.id) };
  });
  const visualizations: InvestigationResults["visualizations"] = plan.group
    ? findings.map(f => ({ kind: "groups", evidence_ids: f.evidence_ids }))
    : findings.length > 1 ? [{ kind: "comparison", evidence_ids: evidence.map(e => e.id) }]
    : plan.filters.length ? [{ kind: "coverage", evidence_ids: findings[0].evidence_ids }] : [];
  return { investigation_id: crypto.randomUUID(), status: "complete", generated_sql: null,
    analysis: { plan, sha256, dataset_rows: rows.length, matched_rows: matched, group_count: groups.size },
    findings, evidence, visualizations };
}
