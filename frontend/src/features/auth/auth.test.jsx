import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { routes } from "@/routes";
import { tokenStore } from "@/services/tokenStore";
import { makeUser, mockApi, renderRoutes, respond, signedIn } from "@/test/utils";

const TOKENS = { access_token: "access-1", refresh_token: "refresh-1", token_type: "bearer", expires_in: 3600 };
const STATUS = { "GET /api/v1/system/status": { status: "ok", version: "0.3.0", environment: "test", database: { connected: true, engine: "PostgreSQL" } } };

async function fillAndSubmit(email, password) {
  await userEvent.type(screen.getByLabelText("Email"), email);
  await userEvent.type(screen.getByLabelText("Password"), password);
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

describe("protected routes", () => {
  it("sends anonymous visitors to the sign-in page", async () => {
    mockApi({});
    renderRoutes(routes, ["/overview"]);
    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Main navigation" })).not.toBeInTheDocument();
  });

  it("restores a session from the stored refresh token", async () => {
    mockApi(signedIn());
    renderRoutes(routes, ["/overview"]);
    expect(await screen.findByRole("heading", { level: 1, name: "Overview" })).toBeInTheDocument();
    expect(tokenStore.getRefresh()).toBe("refresh-2");
  });

  it("falls back to the sign-in page when the stored session is no longer valid", async () => {
    sessionStorage.setItem("omniscope.refresh_token", "revoked");
    mockApi({ "POST /api/v1/auth/refresh": respond(401, { error: { code: "unauthorized", message: "Invalid refresh token", details: null } }) });
    renderRoutes(routes, ["/settings"]);
    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
    expect(tokenStore.getRefresh()).toBeNull();
  });
});

describe("sign-in page", () => {
  it("validates the form before calling the API", async () => {
    const fetchMock = mockApi({});
    renderRoutes(routes, ["/login"]);
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Enter your email address")).toBeInTheDocument();
    expect(screen.getByText("Enter your password")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Email"), "not-an-email");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Enter a valid email address")).toBeInTheDocument();
    expect(fetchMock.called("POST", "/api/v1/auth/token")).toHaveLength(0);
  });

  it("signs in and opens the overview", async () => {
    const fetchMock = mockApi({ ...STATUS, "POST /api/v1/auth/token": TOKENS, "GET /api/v1/auth/me": makeUser() });
    renderRoutes(routes, ["/login"]);
    await fillAndSubmit("ava@acme.example", "Correct-Horse-9!");
    expect(await screen.findByRole("heading", { level: 1, name: "Overview" })).toBeInTheDocument();
    expect(fetchMock.called("POST", "/api/v1/auth/token")[0].body).toEqual({ username: "ava@acme.example", password: "Correct-Horse-9!" });
    expect(fetchMock.called("GET", "/api/v1/auth/me")[0].headers.Authorization).toBe("Bearer access-1");
  });

  it("returns to the page the user originally asked for", async () => {
    mockApi({ ...STATUS, "POST /api/v1/auth/token": TOKENS, "GET /api/v1/auth/me": makeUser() });
    renderRoutes(routes, ["/suppliers"]);
    await fillAndSubmit("ava@acme.example", "Correct-Horse-9!");
    expect(await screen.findByRole("heading", { level: 1, name: "Suppliers" })).toBeInTheDocument();
  });

  it("shows the server's message for wrong credentials", async () => {
    mockApi({ "POST /api/v1/auth/token": respond(401, { error: { code: "unauthorized", message: "Incorrect email or password", details: null } }) });
    renderRoutes(routes, ["/login"]);
    await fillAndSubmit("ava@acme.example", "wrong");
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password");
    expect(tokenStore.getRefresh()).toBeNull();
  });

  it("explains rate limiting", async () => {
    mockApi({ "POST /api/v1/auth/token": () => ({ ...respond(429, { error: { code: "rate_limited", message: "Too many", details: null } }) }) });
    renderRoutes(routes, ["/login"]);
    await fillAndSubmit("ava@acme.example", "wrong");
    expect(await screen.findByRole("alert")).toHaveTextContent("Too many failed attempts");
  });

  it("shows a clear message when the backend is unreachable", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    renderRoutes(routes, ["/login"]);
    await fillAndSubmit("ava@acme.example", "Correct-Horse-9!");
    expect(await screen.findByRole("alert")).toHaveTextContent(/cannot reach the omniscope api/i);
  });

  it("redirects an already signed-in user away from the sign-in page", async () => {
    mockApi(signedIn());
    renderRoutes(routes, ["/login"]);
    expect(await screen.findByRole("heading", { level: 1, name: "Overview" })).toBeInTheDocument();
  });
});

describe("top bar session controls", () => {
  it("shows the organization and user, and signs out", async () => {
    const fetchMock = mockApi({ ...signedIn(makeUser({ name: "Ava Admin" })), "POST /api/v1/auth/logout": respond(204) });
    renderRoutes(routes, ["/overview"]);
    expect(await screen.findByRole("button", { name: "Organization selector" })).toHaveTextContent("Acme Ltd");
    await userEvent.click(screen.getByRole("button", { name: "User profile" }));
    expect(await screen.findByText("ava@acme.example")).toBeInTheDocument();
    expect(screen.getByText("Administrator")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("menuitem", { name: /sign out/i }));
    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
    await waitFor(() => expect(fetchMock.called("POST", "/api/v1/auth/logout")).toHaveLength(1));
    expect(fetchMock.called("POST", "/api/v1/auth/logout")[0].body).toEqual({ refresh_token: "refresh-2" });
    expect(tokenStore.getRefresh()).toBeNull();
  });
});
