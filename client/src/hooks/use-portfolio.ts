import { useQuery } from "@tanstack/react-query";
import { api } from "@shared/routes";

export function usePortfolioSummary() {
  return useQuery({
    queryKey: [api.portfolio.summary.path],
    queryFn: async () => {
      const res = await fetch(api.portfolio.summary.path, { credentials: "include" });
      if (!res.ok) throw new Error("Failed to fetch portfolio summary");
      return api.portfolio.summary.responses[200].parse(await res.json());
    },
  });
}
