import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, post } from "./api";
import type { Run, Product, Catalog } from "./types";
export const useProducts = () =>
  useQuery({
    queryKey: ["all-products"],
    queryFn: () => api<{ items: Product[] }>("/products?page_size=100"),
  });
export const useCatalog = () =>
  useQuery({ queryKey: ["catalog"], queryFn: () => api<Catalog>("/catalog") });
export function useRun(id: string) {
  return useQuery({
    queryKey: ["run", id],
    queryFn: () => api<Run>(`/agents/runs/${id}`),
    enabled: !!id,
    refetchInterval: (q) =>
      ["queued", "running"].includes(q.state.data?.status ?? "") ? 900 : false,
  });
}
export function useStartRun() {
  const cache = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      query: string;
      product_id?: number;
      horizon?: number;
      session_id?: string;
    }) => post<{ id: string }>("/agents/runs", data),
    onSuccess: () => cache.invalidateQueries({ queryKey: ["runs"] }),
  });
}
