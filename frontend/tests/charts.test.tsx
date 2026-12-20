import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Charts } from "@/components/investigation/charts";
import { EvidenceTable } from "@/components/investigation/detail";
import type { InvestigationResults } from "@/lib/schemas";

function comparison(): InvestigationResults {
  const measures = ["Sales", "Profit"].map(column => ({metric: "sum" as const, column}));
  return {
    investigation_id: "01234567-1234-4123-8123-0123456789ab", status: "complete", findings: [], generated_sql: null,
    analysis: {
      matched_rows: 3, dataset_rows: 5, group_count: 3, sha256: "a".repeat(64),
      plan: {
        metric: "sum", column: "Sales", condition: null, measures, filters: [], filter_mode: "all",
        group: "Region", direction: "desc", limit: 20, planner: "Structured",
      },
    },
    visualizations: [{kind: "groups", evidence_ids: ["E1", "E2", "E3"]}, {kind: "groups", evidence_ids: ["E4", "E5"]}],
    evidence: ["30", "20", "10", "-2", "7"].map((value, index) => ({
      id: "E" + (index + 1), source: "test.csv", column: index < 3 ? "Sales" : "Profit",
      metric: "Total", rows: 1, missing: 0, record_numbers: [index % 3 + 1],
      group_value: ["East", "West", "North"][index % 3], value, measure_index: index < 3 ? 0 : 1,
    })),
  };
}

describe("Evidence charts", () => {
  it("keeps groups aligned, marks missing values and links negative bars to their records", () => {
    const results = comparison();
    render(<><Charts results={results}/><EvidenceTable results={results}/></>);
    expect(screen.getByLabelText("North, no data").textContent).toContain("—");
    const bar = screen.getByLabelText("East, -2, evidence E4");
    expect(bar.querySelector(".negative")).toBeTruthy();
    expect(document.querySelector(bar.getAttribute("href")!)?.textContent).toContain("-2");
    fireEvent.change(screen.getByRole("combobox"), {target:{value: "1"}});
    const series = screen.getAllByRole("figure");
    expect(series.map(chart => chart.querySelector(".bar-label")?.textContent)).toEqual(["West","West"]);
  });
  it("shows row coverage from the saved trace", () => {
    const results = comparison();
    results.visualizations = [{ kind: "coverage", evidence_ids: ["E1"] }];
    render(<Charts results={results}/>);
    expect(screen.getByRole("img").getAttribute("aria-label")).toBe("3 of 5 rows match");
    expect(screen.getByText("2 excluded")).toBeTruthy();
  });
});
