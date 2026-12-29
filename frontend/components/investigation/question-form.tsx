"use client";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";
import { api, hosted } from "@/lib/api";
import type { Column } from "@/lib/schemas";

export function QuestionForm({ id, columns }: { id: string; columns: Column[] }) {
  const [question, setQuestion] = useState("");
  const router = useRouter();
  const client = useQueryClient();
  const run = useMutation({
    mutationFn: (query: string) => api.investigate(id, query),
    onSuccess(result) {
      void client.invalidateQueries({ queryKey: ["investigations"] });
      router.push(`/investigations/${result.id}`);
    },
  });
  const examples = suggestions(columns);
  return <form className="question" onSubmit={event => {
    event.preventDefault();
    if (question.trim()) run.mutate(question.trim());
  }}>
    <div className="filter-row">
      <textarea required aria-label="Question" value={question} maxLength={4000} placeholder={examples[0]} rows={2}
        onKeyDown={event => {
          if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            event.currentTarget.form?.requestSubmit();
          }
        }}
        onChange={event => { setQuestion(event.target.value); run.reset(); }} disabled={run.isPending}/>
      <button className="button primary" disabled={!question.trim() || run.isPending || run.isSuccess}>
        {run.isPending ? "Investigating…" : "Investigate"} <ArrowRight size={15}/>
      </button>
    </div>
    <div className="suggestions">{examples.map(example =>
      <button type="button" key={example} disabled={run.isPending}
        onClick={() => { setQuestion(example); run.reset(); }}>{example}</button>)}</div>
    <p className="muted" role="status">{run.isPending
      ? hosted ? "Checking your question and source records. The first AI request may take a minute…" : "Interpreting your question and checking the source records…"
      : "Compare up to four measures by one column. Add up to eight filters after “where”, joined by either “and” or “or”."}</p>
    {run.error && <p className="error" role="alert">{run.error.message}</p>}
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
