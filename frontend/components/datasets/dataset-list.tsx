"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Dataset } from "@/lib/schemas";
import { formatBytes } from "@/lib/utils";
import { EmptyState } from "@/components/ui/empty-state";
import { Status } from "@/components/ui/status";

export function DatasetList({ refreshKey = 0 }: { refreshKey?: number }) { const [items, setItems] = useState<Dataset[]>([]); const [loading, setLoading] = useState(true); const [error, setError] = useState(""); useEffect(() => { let active = true; api.datasets().then(data => { if (active) setItems(data.items); }).catch(err => { if (active) setError(err instanceof Error ? err.message : "Could not load datasets"); }).finally(() => { if (active) setLoading(false); }); return () => { active = false; }; }, [refreshKey]); if (loading) return <p className="muted">Loading datasets…</p>; if (error) return <p role="alert" className="error">{error}</p>; if (!items.length) return <EmptyState title="No datasets yet" description="Upload a CSV or Excel file to begin. Profiling will be added in a later milestone." />; return <div className="list">{items.map(item => <div className="list-row" key={item.id}><div className="file-symbol">{item.file_format.toUpperCase()}</div><div className="row-main"><strong>{item.original_filename}</strong><small>{formatBytes(item.file_size)} · {new Date(item.created_at).toLocaleDateString()}</small></div><Status value={item.profiling_status}/></div>)}</div>; }
