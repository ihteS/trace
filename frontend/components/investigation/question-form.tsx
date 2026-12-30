"use client";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";
import { api, hosted } from "@/lib/api";
import type { Column } from "@/lib/schemas";

type QuestionProps = { id: string; columns: Column[]; parentId?: never; followUp?: never }
  | { id: string; parentId: string; followUp?: string | null; columns?: never };

/** Start an investigation or reply to a saved turn on the same dataset. */
export function QuestionForm({ id, columns, parentId, followUp }: QuestionProps) {
  const [question, setQuestion] = useState("");
  const router = useRouter();
  const client = useQueryClient();
  const run = useMutation({
    mutationFn: (query: string) => api.investigate(id, query, parentId),
    onSuccess(result) {
      void client.invalidateQueries({ queryKey: ["investigations"] });
      router.push(`/investigations/${result.id}`);
    },
  });
  const examples = columns ? suggestions(columns) : [followUp || "How did you calculate that?"];
  const busy = run.isPending || run.isSuccess;
  return <form className="question" onSubmit={event => {
    event.preventDefault();
    if (question.trim() && !busy) run.mutate(question.trim());
  }}>
    {run.error && <div className="refusal" role="alert">{run.error.message}</div>}
    <div className="filter-row">
      <textarea required aria-label={parentId ? "Follow-up question" : "Question"} value={question} maxLength={4000}
        placeholder={parentId ? "Ask a follow-up about this dataset…" : examples[0]} rows={2}
        onKeyDown={event => {
          if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            event.currentTarget.form?.requestSubmit();
          }
        }}
        onChange={event => { setQuestion(event.target.value); run.reset(); }} disabled={busy}/>
      <button className="button primary" disabled={!question.trim() || busy}>
        {busy ? "Investigating…" : parentId ? "Send" : "Investigate"} <ArrowRight size={15}/>
      </button>
    </div>
    <div className="suggestions">{examples.map(example =>
      <button type="button" key={example} disabled={busy}
        onClick={() => { setQuestion(example); run.reset(); }}>{example}</button>)}</div>
    <p className="muted" role="status">{run.isPending
      ? hosted ? "Checking your question and source records. The first AI request may take a minute…" : "Interpreting your question and checking the source records…"
      : parentId ? "Try “Break it down by” followed by a column name, or ask a new question about this file."
      : "Ask about this dataset only. Compare up to four measures and add up to eight filters after “where”."}</p>
  </form>;
}

/** Build questions using the current file's actual columns. */
export function suggestions(columns: Column[]) {
  const numeric = columns.find(column => column.dtype === "number");
  const category = columns.find(column => column.dtype === "text");
  const missing = columns.find(column => column.missing > 0) ?? columns[0];
  const examples: string[] = [];
  if (numeric) {
    const group = category ? ` by ${category.name}` : "";
    const other = columns.find(column => column !== numeric && column.dtype === "number");
    const comparison = other ? `total ${numeric.name} and total ${other.name}` : `average and median ${numeric.name}`;
    examples.push(`Compare ${comparison}${group}`);
    if (numeric.mean && numeric.maximum) {
      examples.push(`Count rows where ${numeric.name} >= ${numeric.mean} and ${numeric.name} <= ${numeric.maximum}`);
    }
  }
  if (numeric && category) examples.push(`Which ${category.name} has the highest total ${numeric.name}?`);
  if (category) examples.push(`How many distinct values are in ${category.name}?`);
  if (numeric) examples.push(`Average of ${numeric.name}`, `What is the median value of ${numeric.name}?`);
  if (missing.missing) examples.push(`Missing in ${missing.name}`);
  if (!examples.length) examples.push("How many rows?");

  return examples;
}
