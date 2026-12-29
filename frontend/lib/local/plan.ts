import type { Column } from "../schemas";
import type { Condition, Measure, Plan } from "./types";
import { numeric } from "./table";

const metrics: Record<string, Measure["metric"]> = {
  average: "mean", avg: "mean", mean: "mean", typical: "median", median: "median",
  minimum: "min", min: "min", lowest: "min", maximum: "max", max: "max", highest: "max",
  sum: "sum", total: "sum", combined: "sum", count: "count", distinct: "unique", unique: "unique",
  different: "unique", missing: "missing", empty: "missing", blank: "missing",
};
const operators: [RegExp, Condition["operator"]][] = [
  [/^(?:>=|≥|at least\b|greater than or equal to\b)/i, "ge"],
  [/^(?:<=|≤|at most\b|less than or equal to\b)/i, "le"],
  [/^(?:!=|<>|≠|not equal to\b|not\b)/i, "ne"],
  [/^(?:>|above\b|over\b|greater than\b|more than\b|after\b)/i, "gt"],
  [/^(?:<|below\b|under\b|less than\b|fewer than\b|before\b)/i, "lt"],
  [/^(?:==?|equal to\b|equals?\b|in\b)/i, "eq"],
];
function fail(): never {
  throw new Error("Use the exact column names. Try a suggestion, then add filters after “where”.");
}

function filters(text: string, fields: Column[]): Pick<Plan, "filters" | "filter_mode"> {
  if (!text) return { filters: [], filter_mode: "all" };
  const normalized = text.replace(/\bor equal to\b/gi, "or_equal_to")
    .replace(/\bbetween\s+([+-]?[\d.]+)\s+and\s+([+-]?[\d.]+)/gi, ">= $1 and <= $2");
  const quoted = normalized.match(/"[^"]*"|'[^']*'/g);
  if (quoted?.some(value => /\s(and|or)\s/i.test(value))) fail();
  const parts = normalized.split(/\s+(and|or)\s+/i);
  const modes = new Set(parts.filter((_, i) => i % 2).map(s => s.toLowerCase()));
  if (modes.size > 1 || parts.length > 15) throw new Error("Use up to eight filters joined by either “and” or “or”.");
  let prior: Column | undefined;
  const conditions = parts.filter((_, i) => i % 2 === 0).map((part): Condition => {
    let clause = part.replace(/or_equal_to/gi, "or equal to").trim();
    const named = fields.find(c => clause.toLowerCase().startsWith(c.name.toLowerCase()) &&
      /^(?:\s|[=!<>≤≥≠])/.test(clause.slice(c.name.length)));
    if (named) clause = clause.slice(named.name.length).trim();
    const field = named ?? prior;
    if (!field) fail();
    prior = field;
    const verb = /^(?:is|are|was|were)\s+/i.test(clause);
    clause = clause.replace(/^(?:is|are|was|were)\s+/i, "");
    const op = operators.find(([pattern]) => pattern.test(clause));
    if (!op && !verb) fail();
    const operator = op?.[1] ?? "eq";
    const value = (op ? clause.replace(op[0], "") : clause).trim().replace(/^(["'])(.*)\1$/, "$2");
    if (!value || value.length > 240 || /[=<>]/.test(value)) fail();
    if (field.dtype === "number" && !numeric(value)) throw new Error("Use a numeric filter value for " + field.name + ".");
    if (field.dtype !== "number" && !["eq","ne"].includes(operator) && !/^\d{4}-\d\d-\d\d$/.test(value))
      throw new Error("Use equality for text or YYYY-MM-DD for dates.");
    return { column: field.name, operator, value };
  });
  return { filters: conditions, filter_mode: modes.has("or") ? "any" : "all" };
}

function measures(text: string, fields: Column[]): Measure[] {
  const clauses = text.split(/\s*,\s*(?:and\s+)?|\s+(?:and|versus|vs\.?)\s+/i);
  if (clauses.length > 4) throw new Error("Compare up to four measures at once.");
  const parts = clauses.map(clause => {
    let body = clause.trim().replace(/^(?:the\s+)?(?:how many|number of|count of) (?=(?:different|unique|distinct|missing) )/i, "");
    if (/^(?:(?:how many|number of|count of|total|count) )?(?:rows?|records?|entries)(?: count| are there(?: in (?:the |this )?dataset)?)?$/i.test(body))
      return { metric: "rows" as const };
    if (/^(?:how many columns(?: are there)?|column count|count columns)$/i.test(body))
      return { metric: "columns" as const };
    if (/^how much did we (?:sell|earn)(?: in total)?$/i.test(body))
      body = /sell/i.test(body) ? "total Sales" : "total Revenue";
    const exact = fields.find(f => f.name.toLowerCase() === body.toLowerCase());
    if (exact) return { field: exact };
    const first = body.split(" ")[0].toLowerCase();
    if (!Object.hasOwn(metrics, first)) fail();
    const rest = body.slice(first.length).trim();
    const name = rest.replace(/^(?:values?\s+)?(?:are\s+)?(?:of|in|for)\s+(?:the\s+)?/i, "");
    const field = fields.find(f => f.name.toLowerCase() === rest.toLowerCase()) ??
      fields.find(f => f.name.toLowerCase() === name.toLowerCase());
    if (rest && !field) fail();
    return { metric: metrics[first], field };
  });
  const result: Measure[] = [];
  for (const [index, part] of parts.entries()) {
    const previous = result.at(-1);
    const metric = part.metric ?? (previous?.column ? previous.metric : "sum");
    const field = part.field ?? parts.slice(index + 1).find(p => p.field)?.field ?? parts[index - 1]?.field;
    const column = ["rows", "columns"].includes(metric) ? null : field?.name ?? previous?.column ?? fail();
    if (column && !["count","missing","unique"].includes(metric) && fields.find(f => f.name === column)?.dtype !== "number")
      throw new Error("Choose a numeric column for " + metric + ".");
    if (result.some(m => m.column === column && m.metric === metric)) throw new Error("Choose distinct measures.");
    result.push({ metric, column });
  }
  return result;
}

/** Interpret only supported clauses, with no remote fallback or executable expressions. */
export function planQuestion(question: string, columns: Column[]): Plan {
  const fields = [...columns].sort((a,b) => b.name.length - a.name.length);
  let text = question.trim().replace(/[?]$/, "").trim().replace(/\s+/g, " ")
    .replace(/^(?:(?:please|can you|could you|show me|tell me|what is|what are|what's|give me|calculate|compare|plot|chart|show|find|the|a chart of) )+/i, "")
    .replace(/ (?:as a|and show a|with a) (?:bar )?chart$/i, "");
  let group: string | null = null, limit = 20;
  let direction: Plan["direction"] = "desc";
  const resolve = (name: string) => fields.find(c => c.name.toLowerCase() === name.toLowerCase())?.name ?? fail();
  const winner = text.match(/^(?:which|what) (.+?) (?:has|had|have) (?:the )?(highest|lowest|most|least) (.+)$/i);
  const ranked = text.match(/^(top|bottom) (\d+) (.+?) by (.+)$/i);
  if (winner) {
    group = resolve(winner[1]);
    direction = /lowest|least/i.test(winner[2]) ? "asc" : "desc";
    text = winner[3];
  } else if (ranked) {
    group = resolve(ranked[3]);
    direction = ranked[1].toLowerCase() === "bottom" ? "asc" : "desc";
    limit = Number(ranked[2]);
    if (limit < 1 || limit > 20) throw new Error("Choose between 1 and 20 groups.");
    text = ranked[4];
  } else {
    const grouping = text.match(/ (?:grouped by|by|per|for each|across) (.+?)(?= where |$)/i);
    if (grouping) { group = resolve(grouping[1]); text = text.replace(grouping[0], ""); }
  }
  text = text.replace(/^(?:how many|count) (?:rows|records|orders) (?:have|with|had) /i, "count rows where ");
  const split = text.split(/ where /i);
  if (split.length > 2 || split[1] === "") fail();
  let conditions = split[1] ?? "";
  if (!conditions) {
    const implicit = text.match(/^(how much did we (?:sell|earn)|total .+?|sum .+?|average .+?|how many (?:rows|orders|records)) in (.+)$/i);
    if (implicit && !/^total$/i.test(implicit[2])) {
      const categories = fields.filter(c => c.dtype === "text");
      if (categories.length !== 1) throw new Error("Name the filter column, for example “where Region is West”.");
      conditions = categories[0].name + " = " + implicit[2];
      split[0] = implicit[1].replace(/^how many /i, "count ");
    }
  }
  const restrictions = filters(conditions, fields);
  const selected = measures(split[0], fields);
  if (selected.some(m => m.metric === "columns") && (group || selected.length > 1 || conditions)) fail();
  return { ...selected[0], measures: selected, group, ...restrictions, condition: restrictions.filters[0] ?? null,
    direction, limit, planner: "Browser · column and filter matching" };
}
