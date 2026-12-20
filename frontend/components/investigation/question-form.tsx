"use client";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";
import { api } from "@/lib/api";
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
  const numeric = columns.find(column => column.dtype === "number");
  const category = columns.find(column => column.dtype === "text");
  const missing = columns.find(column => column.missing > 0) ?? columns[0];
  const examples: string[] = [];
  if (numeric && category) examples.push(`Which ${category.name} has the highest total ${numeric.name}?`);
  if (category) examples.push(`How many distinct values are in ${category.name}?`);
  if (numeric) examples.push(`Average of ${numeric.name}`, `What is the median value of ${numeric.name}?`);
  if (missing.missing) examples.push(`Missing in ${missing.name}`);
  if (!examples.length) examples.push("How many rows?");

  return <form className="question" onSubmit={event => {
    event.preventDefault();
    if (question.trim()) run.mutate(question.trim());
  }}>
    <div className="filter-row">
      <input required aria-label="Question" value={question} maxLength={4000} placeholder={examples[0]}
        onChange={event => { setQuestion(event.target.value); run.reset(); }} disabled={run.isPending}/>
      <button className="button primary" disabled={!question.trim() || run.isPending || run.isSuccess}>
        {run.isPending ? "Investigating…" : "Investigate"} <ArrowRight size={15}/>
      </button>
    </div>
    <div className="suggestions">{examples.map(example =>
      <button type="button" key={example} disabled={run.isPending}
        onClick={() => { setQuestion(example); run.reset(); }}>{example}</button>)}</div>
    <p className="muted" role="status">{run.isPending
      ? "Interpreting your question and checking the source records…"
      : "Ask in plain English. Compare groups, rank results or filter by one condition. Calculations run locally."}</p>
    {run.error && <p className="error" role="alert">{run.error.message}</p>}
  </form>;
}
