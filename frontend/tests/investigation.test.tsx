import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { QuestionForm } from "../components/investigation/question-form";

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
