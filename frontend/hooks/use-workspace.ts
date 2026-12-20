import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function useWorkspace() {
  const datasets = useQuery({ queryKey: ["datasets"], queryFn: api.datasets });
  const history = useQuery({ queryKey: ["investigations"], queryFn: api.investigations });
  return {
    datasets: datasets.data?.items ?? [], history: history.data?.items ?? [],
    loading: datasets.isPending || history.isPending, error: datasets.error || history.error,
  };
}
