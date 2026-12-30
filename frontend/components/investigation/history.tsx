import Link from "next/link";
import { Status } from "@/components/ui/status";
import type { Investigation, Dataset } from "@/lib/schemas";

export function History({ items, datasets }: { items: Investigation[]; datasets: Dataset[] }) {
  const names = new Map(datasets.map(item => [item.id, item.original_filename]));
  return <div className="list">{items.map(item =>
    <Link href={`/investigations/${item.id}`} className="list-row" key={item.id}>
      <div className="row-main">
        <strong>{item.user_query}</strong>
        <small>{item.parent_id && "Reply · "}{names.get(item.dataset_id)} · {new Date(item.created_at).toLocaleString()}</small>
      </div>
      <Status value={item.status}/>
    </Link>)}</div>;
}
