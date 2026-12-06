"use client";
import { useState } from "react";
import { api } from "@/lib/api";

export function UploadForm({ onUploaded }: { onUploaded?: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function submit(event: React.FormEvent) { event.preventDefault(); if (!file) return; setBusy(true); setMessage(""); try { await api.upload(file); setFile(null); setMessage("Dataset uploaded. Profiling is not available yet."); onUploaded?.(); } catch (error) { setMessage(error instanceof Error ? error.message : "Upload failed"); } finally { setBusy(false); } }
  return <form onSubmit={submit} className="upload-form"><label className="drop-zone"><span className="upload-icon">↑</span><strong>{file ? file.name : "Choose a dataset to upload"}</strong><small>CSV or Excel · maximum 25 MB</small><input aria-label="Dataset file" type="file" accept=".csv,.xlsx,.xls" onChange={event => setFile(event.target.files?.[0] ?? null)} /></label><button className="button primary" disabled={!file || busy}>{busy ? "Uploading…" : "Upload dataset"}</button>{message && <p role="status" className="form-message">{message}</p>}</form>;
}
