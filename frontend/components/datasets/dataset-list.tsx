import Link from "next/link";
import type { Dataset } from "@/lib/schemas";
import { formatBytes } from "@/lib/utils";
import { EmptyState } from "@/components/ui/empty-state";
import { ChevronRight } from "lucide-react";

export function DatasetList({ items }: { items: Dataset[] }) {
  if (!items.length) return <EmptyState title="No datasets yet" description="Upload a CSV or Excel file to see its column statistics."/>;
  return <div className="list">{items.map(item =>
    <Link className="list-row" key={item.id} href={`/datasets/${item.id}`}>
      <div className="file-symbol">{item.file_format.toUpperCase()}</div>
      <div className="row-main">
        <strong>{item.original_filename}</strong>
        <small>{item.profiling_status === "complete" ? `${item.row_count?.toLocaleString()} rows · ${item.column_count} columns` : "Re-upload to profile"} · {formatBytes(item.file_size)}</small>
      </div>
      <ChevronRight size={16}/>
    </Link>)}</div>;
}
