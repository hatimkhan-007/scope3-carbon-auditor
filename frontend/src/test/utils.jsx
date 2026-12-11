import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { AuthProvider } from "@/features/auth/AuthContext";

export function createTestQueryClient() {
  return new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
}

export function renderWithProviders(ui) {
  return render(<QueryClientProvider client={createTestQueryClient()}>{ui}</QueryClientProvider>);
}

/** Render a route table with query and auth providers, as the real app does. */
export function renderRoutes(routes, initialEntries) {
  const router = createMemoryRouter(routes, { initialEntries });
  const utils = render(
    <QueryClientProvider client={createTestQueryClient()}>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </QueryClientProvider>,
  );
  return { ...utils, router };
}

// -- fetch mocking -----------------------------------------------------------------------------

export function respond(status, body) {
  return { __response: true, status, body };
}

function toResponse(result) {
  if (result?.__response) {
    return result.status === 204
      ? new Response(null, { status: 204 })
      : new Response(JSON.stringify(result.body), { status: result.status, headers: { "Content-Type": "application/json" } });
  }
  return new Response(JSON.stringify(result), { status: 200, headers: { "Content-Type": "application/json" } });
}

function parseBody(raw) {
  if (!raw) return undefined;
  try {
    return JSON.parse(raw);
  } catch {
    return Object.fromEntries(new URLSearchParams(raw));
  }
}

/**
 * Route-based fetch mock. Keys look like "GET /api/v1/users". Values are response data, a
 * respond(status, body) result, or a function ({ body, params, headers }) returning either.
 * Unhandled requests fail the test loudly with a 500.
 */
export function mockApi(handlers) {
  const calls = [];
  const fn = vi.fn(async (url, init = {}) => {
    const parsed = new URL(String(url));
    const method = (init.method ?? "GET").toUpperCase();
    const call = { method, path: parsed.pathname, params: parsed.searchParams, body: parseBody(init.body), headers: init.headers ?? {} };
    calls.push(call);
    const handler = handlers[`${method} ${parsed.pathname}`];
    if (handler === undefined) {
      return toResponse(respond(500, { error: { code: "unmocked", message: `Unmocked request: ${method} ${parsed.pathname}`, details: null } }));
    }
    return toResponse(typeof handler === "function" ? handler(call) : handler);
  });
  vi.stubGlobal("fetch", fn);
  fn.calls = calls;
  fn.called = (method, path) => calls.filter((c) => c.method === method && c.path === path);
  return fn;
}

export function mockFetchJson(body, status = 200) {
  return mockApi({ "GET /api/v1/system/status": respond(status, body) });
}

export function mockFetchNetworkFailure() {
  const fn = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));
  vi.stubGlobal("fetch", fn);
  return fn;
}

// -- signed-in fixtures ------------------------------------------------------------------------

export const ADMIN_PERMISSIONS = [
  "dashboard:read", "users:read", "users:manage", "roles:read", "roles:manage", "settings:manage",
  "entities:read", "entities:manage", "periods:read", "periods:write", "periods:submit",
  "periods:approve", "periods:lock", "approvals:decide",
];
export const VIEWER_PERMISSIONS = ["dashboard:read", "entities:read", "periods:read"];

export function makeUser({ permissions = ADMIN_PERMISSIONS, roles = ["administrator"], name = "Ava Admin", id = "user-1" } = {}) {
  return {
    id,
    email: "ava@acme.example",
    full_name: name,
    supplier_id: null,
    tenant: { id: "tenant-1", name: "Acme Ltd", slug: "acme" },
    roles,
    permissions,
  };
}

/** Handlers that make the app restore a signed-in session on load. */
export function signedIn(user = makeUser(), extra = {}) {
  sessionStorage.setItem("omniscope.refresh_token", "stored-refresh-token");
  return {
    "POST /api/v1/auth/refresh": { access_token: "access-1", refresh_token: "refresh-2", token_type: "bearer", expires_in: 3600 },
    "GET /api/v1/auth/me": user,
    "GET /api/v1/system/status": { status: "ok", version: "0.3.0", environment: "test", database: { connected: true, engine: "PostgreSQL" } },
    ...extra,
  };
}

export const page = (items, extra = {}) => ({ items, total: items.length, page: 1, page_size: 10, ...extra });

export const ENTITY = {
  id: "entity-1", name: "Acme Group", legal_name: null, country_code: "DE", parent_entity_id: null,
  consolidation_approach: "operational_control", is_active: true, created_at: "2026-01-01T00:00:00Z",
};

export function makePeriod(overrides = {}) {
  return {
    id: "period-1", entity_id: "entity-1", name: "FY2026", fiscal_year: 2026, start_date: "2026-01-01",
    end_date: "2026-12-31", consolidation_approach: "operational_control", status: "draft",
    calculation_status: "not_started", approval_status: "not_requested", locked_at: null, locked_by: null,
    engine_version: null, allowed_next_statuses: ["data_collection"], created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z", ...overrides,
  };
}
