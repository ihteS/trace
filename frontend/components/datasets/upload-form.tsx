"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileUp } from "lucide-react";
import { api, hosted } from "@/lib/api";

export function UploadForm() {
  const [file, setFile] = useState<File | null>(null);
  const router = useRouter();
  const client = useQueryClient();
  const upload = useMutation({
    mutationFn: api.upload,
    onSuccess(dataset) {
      void client.invalidateQueries({ queryKey: ["datasets"] });
      router.push(`/datasets/${dataset.id}`);
    },
  });

  return <form className="upload-form" onSubmit={event => {
    event.preventDefault();
    if (file) upload.mutate(file);
  }}>
    <label className="drop-zone">
      <FileUp className="upload-icon" size={26}/>
      <strong>{file?.name || "Choose a dataset to upload"}</strong>
      <small>CSV, XLSX or XLS · Up to {hosted ? 4 : 25} MB</small>
      <input aria-label="Dataset file" type="file" accept=".csv,.xlsx,.xls" disabled={upload.isPending}
        onChange={event => { upload.reset(); setFile(event.target.files?.[0] ?? null); }}/>
    </label>
    <p className="muted">Use a header row and up to 100,000 data rows. For Excel, upload values on the first sheet.</p>
    <button className="button primary" disabled={!file || upload.isPending || upload.isSuccess}>
      {upload.isPending ? "Profiling…" : upload.isSuccess ? "Opening profile…" : "Upload and profile"}
    </button>
    {upload.error && <p role="alert" className="error">{upload.error.message}</p>}
  </form>;
}
