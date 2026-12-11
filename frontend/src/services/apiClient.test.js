import { ApiError, request, setUnauthorizedHandler } from "@/services/apiClient";
import { tokenStore } from "@/services/tokenStore";
import { mockApi, mockFetchNetworkFailure, respond } from "@/test/utils";

const TOKENS = { access_token: "new-access", refresh_token: "new-refresh", token_type: "bearer", expires_in: 3600 };

describe("apiClient", () => {
  it("sends the access token as a bearer header", async () => {
    tokenStore.set({ access_token: "abc", refresh_token: "r" });
    const fetchMock = mockApi({ "GET /api/v1/users": { items: [] } });
    await request("/api/v1/users");
    expect(fetchMock.calls[0].headers.Authorization).toBe("Bearer abc");
  });

  it("does not send a token for unauthenticated calls", async () => {
    tokenStore.set({ access_token: "abc", refresh_token: "r" });
    const fetchMock = mockApi({ "POST /api/v1/auth/token": TOKENS });
    await request("/api/v1/auth/token", { method: "POST", form: { username: "a", password: "b" }, auth: false });
    expect(fetchMock.calls[0].headers.Authorization).toBeUndefined();
    expect(fetchMock.calls[0].body).toEqual({ username: "a", password: "b" });
  });

  it("parses the standard error envelope", async () => {
    mockApi({ "POST /api/v1/entities": respond(422, { error: { code: "validation_error", message: "Request validation failed", details: [{ field: "name", message: "too short" }] } }) });
    await expect(request("/api/v1/entities", { method: "POST", body: {} })).rejects.toMatchObject({
      name: "ApiError", status: 422, code: "validation_error", message: "Request validation failed",
      details: [{ field: "name", message: "too short" }],
    });
  });

  it("reports an unreachable backend as a network error", async () => {
    mockFetchNetworkFailure();
    const error = await request("/api/v1/users", { auth: false }).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 0, code: "network_error" });
  });

  it("refreshes an expired session once and retries the request", async () => {
    tokenStore.set({ access_token: "expired", refresh_token: "old-refresh" });
    let attempts = 0;
    const fetchMock = mockApi({
      "GET /api/v1/users": () => (++attempts === 1 ? respond(401, { error: { code: "unauthorized", message: "expired", details: null } }) : { items: ["ok"] }),
      "POST /api/v1/auth/refresh": TOKENS,
    });
    expect(await request("/api/v1/users")).toEqual({ items: ["ok"] });
    expect(fetchMock.called("POST", "/api/v1/auth/refresh")).toHaveLength(1);
    expect(fetchMock.called("POST", "/api/v1/auth/refresh")[0].body).toEqual({ refresh_token: "old-refresh" });
    expect(tokenStore.getAccess()).toBe("new-access");
    expect(tokenStore.getRefresh()).toBe("new-refresh");
  });

  it("shares one refresh between concurrent failed requests", async () => {
    tokenStore.set({ access_token: "expired", refresh_token: "old-refresh" });
    const seen = new Set();
    const fetchMock = mockApi({
      "GET /api/v1/a": (call) => (call.headers.Authorization === "Bearer expired" ? respond(401, { error: { message: "x" } }) : { ok: "a" }),
      "GET /api/v1/b": (call) => (call.headers.Authorization === "Bearer expired" ? respond(401, { error: { message: "x" } }) : { ok: "b" }),
      "POST /api/v1/auth/refresh": (call) => { seen.add(call.body.refresh_token); return TOKENS; },
    });
    const [a, b] = await Promise.all([request("/api/v1/a"), request("/api/v1/b")]);
    expect([a.ok, b.ok]).toEqual(["a", "b"]);
    expect(fetchMock.called("POST", "/api/v1/auth/refresh")).toHaveLength(1);
  });

  it("ends the session when the refresh token is rejected", async () => {
    tokenStore.set({ access_token: "expired", refresh_token: "dead" });
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    mockApi({
      "GET /api/v1/users": respond(401, { error: { code: "unauthorized", message: "expired", details: null } }),
      "POST /api/v1/auth/refresh": respond(401, { error: { code: "unauthorized", message: "bad", details: null } }),
    });
    await expect(request("/api/v1/users")).rejects.toMatchObject({ status: 401 });
    expect(handler).toHaveBeenCalledTimes(1);
    expect(tokenStore.getAccess()).toBeNull();
    expect(tokenStore.getRefresh()).toBeNull();
    setUnauthorizedHandler(() => {});
  });

  it("returns null for 204 responses", async () => {
    mockApi({ "POST /api/v1/auth/logout": respond(204) });
    expect(await request("/api/v1/auth/logout", { method: "POST", body: {}, auth: false })).toBeNull();
  });

  it("keeps the refresh token in sessionStorage and the access token only in memory", () => {
    tokenStore.set({ access_token: "mem-only", refresh_token: "persisted" });
    expect(sessionStorage.getItem("omniscope.refresh_token")).toBe("persisted");
    expect(JSON.stringify({ ...sessionStorage, ...localStorage })).not.toContain("mem-only");
  });
});
