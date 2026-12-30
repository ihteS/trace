import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { QuestionForm } from "../components/investigation/question-form";
import { InvestigationDetail } from "../components/investigation/detail";

const { push } = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const id = "01234567-1234-4123-8123-0123456789ab";
const columns = [
  { name: "Price", dtype: "number" as const, missing: 1, mean: "3", minimum: "2", maximum: "4", total: "6" },
];

function questionForm() {
  render(<QueryClientProvider client={new QueryClient()}>
    <QuestionForm id={id} columns={columns}/>
  </QueryClientProvider>);
  fireEvent.click(screen.getByText("Average of Price"));
  fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
}

afterEach(() => { vi.unstubAllGlobals(); vi.clearAllMocks(); });

describe("profile questions", () => {
  it("restores a thread, keeps refused questions editable and sends the current parent only", async () => {
    const parent = "01234567-1234-4123-8123-0123456789ac";
    const next = "01234567-1234-4123-8123-0123456789ad";
    const item = { dataset_id: id, status: "complete", created_at: "2026-01-01" };
    const findings = [{ claim: "The mean of Price is 3.", evidence_ids: ["E1"] }];
    const request = vi.fn()
      .mockResolvedValueOnce(Response.json({
        turns: [
          { ...item, id, user_query: "Total Price", findings: [{ claim: "The total is 6.", evidence_ids: ["E1"] }] },
          { ...item, id: parent, parent_id: id, user_query: "And the average?", findings },
        ],
        results: {
          investigation_id: parent, status: "complete", generated_sql: null, findings, visualizations: [],
          evidence: [{ id: "E1", source: "items.csv", column: "Price", metric: "Mean", value: "3",
            rows: 2, missing: 0, measure_index: 0, group_value: null, record_numbers: [1, 2] }],
          analysis: { sha256: "a", dataset_rows: 2, matched_rows: 2, group_count: 1,
            plan: { metric: "mean", column: "Price", measures: [{ metric: "mean", column: "Price" }],
              group: null, condition: null, filters: [], filter_mode: "all", direction: "desc", limit: 20, planner: "Follow-up" } },
          follow_up: "What about the median?",
        },
      }))
      .mockResolvedValueOnce(Response.json({ detail: "I can only investigate this dataset." }, { status: 422 }))
      .mockResolvedValueOnce(Response.json({ ...item, id: next, parent_id: parent, user_query: "What about the median?" }));
    vi.stubGlobal("fetch", request);
    render(<QueryClientProvider client={new QueryClient()}><InvestigationDetail id={parent}/></QueryClientProvider>);
    const input = await screen.findByRole("textbox", { name: "Follow-up question" });
    expect(screen.getByText("The total is 6.")).toBeTruthy();
    expect(screen.getByText("[E1]").getAttribute("href")).toBe("#evidence-E1");
    fireEvent.change(input, { target: { value: "Tell me a story" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect((await screen.findByRole("alert")).textContent).toContain("only investigate");
    expect(push).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "What about the median?" }));
    fireEvent.keyDown(input, { key: "Enter" });
    await waitFor(() => expect(push).toHaveBeenCalledWith("/investigations/" + next));
    expect(JSON.parse(request.mock.calls[2][1].body)).toEqual({
      dataset_id: id, parent_id: parent, question: "What about the median?",
    });
  });

  it("sends the selected question and opens the persisted investigation", async () => {
    const request = vi.fn().mockResolvedValue(Response.json({
      id, dataset_id: id, status: "complete", user_query: "Average of Price", created_at: "2026-01-01",
    }));
    vi.stubGlobal("fetch", request);
    questionForm();
    await waitFor(() => expect(push).toHaveBeenCalledWith("/investigations/" + id));
    expect(JSON.parse(request.mock.calls[0][1].body)).toEqual({ dataset_id: id, question: "Average of Price" });
  });

  it("shows the API explanation without navigating on failure", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ detail: "No profile" }, { status: 422 })));
    questionForm();
    expect((await screen.findByRole("alert")).textContent).toBe("No profile");
    expect(push).not.toHaveBeenCalled();
  });
});
