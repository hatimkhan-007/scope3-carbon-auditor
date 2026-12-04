import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/services/apiClient";

export function useSystemStatus() {
  return useQuery({
    queryKey: ["system", "status"],
    queryFn: ({ signal }) => apiGet("/api/v1/system/status", signal),
  });
}
