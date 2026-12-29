// @vitest-environment node
import { describe, expect, it } from "vitest";
import { utils, write } from "xlsx";
import { investigationResultsSchema } from "@/lib/schemas";
import { analyze } from "@/lib/local/analyze";
import { table } from "@/lib/local/table";
import { listSources } from "@/lib/local/storage";

const csv = (value: string) => table(new TextEncoder().encode(value).buffer, "sales.csv");
const data = csv("Region,Sales,Cost,Day\nEast,0.1,10,2025-01-03\nWest,0.2,4,2025-01-04\nEast,0.2,,2025-02-05\nWest,,3,2025-01-03");
const ask = (q: string) => investigationResultsSchema.parse(analyze(data, "sales.csv", "a".repeat(64), q));

describe("browser-only investigations", () => {
  it("links findings and chart bars to exact decimal evidence after filtering", () => {
    const result = ask("Compare total Sales and total Cost by Region where Sales >= 0.1 and Day before 2025-02-06");
    expect(result.evidence.map(e => e.value)).toEqual(["0.3", "0.2", "10", "4"]);
    expect(result.evidence[0]).toMatchObject({ group_value: "East", record_numbers: [1,3] });
    expect(result.evidence[2]).toMatchObject({ missing: 1, record_numbers: [1] });
    expect(result.analysis).toMatchObject({ matched_rows: 3, dataset_rows: 4, group_count: 2 });
    expect(result.findings.map(f => f.evidence_ids)).toEqual([["E1","E2"],["E3","E4"]]);
    expect(result.visualizations.map(v => v.evidence_ids)).toEqual(result.findings.map(f => f.evidence_ids));
  });

  it("handles ties, empty cells, multiple measures, dates and coverage", () => {
    expect(ask("Bottom 1 Region by total Sales").evidence[0].group_value).toBe("West");
    expect(ask("Which Region has the most rows?").findings[0].claim).toContain("East, West");
    expect(ask("Compare average and median Sales where Region is east").evidence.map(e => e.value)).toEqual(["0.15","0.15"]);
    expect(ask("Missing in Sales").evidence[0].record_numbers).toEqual([4]);
    expect(ask("How many distinct values are in Region?").evidence[0].value).toBe("2");
    expect(ask('Count rows where Region = "East" or Region = "West"').evidence[0].value).toBe("4");
    const filtered = ask("Count rows where Sales < 0.2 or Cost <= 3");
    expect(filtered.evidence[0].record_numbers).toEqual([1,4]);
    expect(filtered.visualizations[0].kind).toBe("coverage");
  });

  it("rejects unsupported questions, invalid dates, mixed logic and empty measurements", () => {
    for (const q of ["forecast sales", "total Sales where Day before 2026-02-30",
      "count rows where Region = North", "total Sales where Cost = 3", "mean Region",
      "count rows where Cost = 3 or Sales >= 1 and Region is west"]) expect(() => ask(q)).toThrow();
  });

  it("checks CSV structure and rejects Excel formulas", () => {
    expect(() => csv("a,A\n1,2")).toThrow(/unique/);
    expect(() => csv("a,b\n1")).toThrow();
    const workbook = utils.book_new();
    const sheet = utils.aoa_to_sheet([["Amount","Day"],[2,new Date(2025,1,3)]]);
    utils.book_append_sheet(workbook, sheet);
    const load = () => table(write(workbook, { type: "array", bookType: "xlsx" }), "data.xlsx");
    expect(load().columns[0].total).toBe("2");
    expect(load().rows[0][1]).toBe("2025-02-03");
    sheet.A2.f = "1+1";
    expect(load).toThrow(/formulas/);
  });

  it("lists only supported files and reopens the selected path each time", async () => {
    let reads = 0;
    const folder = {
      async *values() {
        yield { kind: "directory", name: "other.csv" };
        for (const name of ["data.CSV", "~$copy.xlsx", "notes.txt"]) yield { kind: "file", name };
      },
      async getFileHandle() { return { getFile: () => ++reads }; },
    } as unknown as FileSystemDirectoryHandle;
    const sources = await listSources(folder);
    expect(sources.map(s => s.path)).toEqual(["data.CSV"]);
    expect(reads).toBe(0);
    await sources[0].read();
    await sources[0].read();
    expect(reads).toBe(2);
  });
});
