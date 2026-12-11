import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { createBrowserRouter, RouterProvider } from "react-router-dom";
import { AuthProvider } from "@/features/auth/AuthContext";
import { routes } from "@/routes";

const router = createBrowserRouter(routes);

// Retry only transient failures (network errors and 5xx). Client errors such as 401, 403, 404
// and 422 will not change on a second attempt.
function shouldRetry(failureCount, error) {
  const transient = error?.status === 0 || error?.status >= 500;
  return transient && failureCount < 1;
}

function App() {
  const [queryClient] = useState(
    () => new QueryClient({ defaultOptions: { queries: { retry: shouldRetry, refetchOnWindowFocus: false } } }),
  );
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </QueryClientProvider>
  );
}

export { App as default };
