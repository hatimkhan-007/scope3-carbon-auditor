import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { routes } from "@/routes";
import { ENTITY, makeUser, mockApi, page, renderRoutes, respond, signedIn, VIEWER_PERMISSIONS } from "@/test/utils";

const TENANT = { id: "tenant-1", name: "Acme Ltd", slug: "acme", is_active: true, created_at: "2026-01-01T00:00:00Z" };
const ROLES = [
  { id: "r1", name: "administrator", description: "Full access", is_system: true, permissions: ["users:manage", "periods:read"] },
  { id: "r2", name: "analyst", description: "Loads data", is_system: true, permissions: ["periods:read"] },
  { id: "r3", name: "supplier", description: "External supplier", is_system: true, permissions: [] },
  { id: "r4", name: "data_steward", description: "Custom role", is_system: false, permissions: ["periods:read"] },
];
const CATALOG = [
  { code: "users:manage", module: "settings", description: "Create users" },
  { code: "periods:read", module: "reporting_periods", description: "View periods" },
  { code: "periods:write", module: "reporting_periods", description: "Edit periods" },
];
const USERS = [
  { id: "user-1", email: "ava@acme.example", full_name: "Ava Admin", is_active: true, supplier_id: null, roles: ["administrator"], last_login_at: null, created_at: "2026-01-01T00:00:00Z" },
  { id: "user-2", email: "ben@acme.example", full_name: "Ben Analyst", is_active: true, supplier_id: null, roles: ["analyst"], last_login_at: "2026-02-01T10:00:00Z", created_at: "2026-01-02T00:00:00Z" },
];

function setup(user = makeUser(), extra = {}) {
  return mockApi(
    signedIn(user, {
      "GET /api/v1/tenant": TENANT,
      "GET /api/v1/entities": page([ENTITY]),
      "GET /api/v1/users": page(USERS),
      "GET /api/v1/roles": ROLES,
      "GET /api/v1/permissions": CATALOG,
      ...extra,
    }),
  );
}

async function openSettings(tab) {
  renderRoutes(routes, ["/settings"]);
  await screen.findByRole("heading", { level: 1, name: "Settings" });
  if (tab) await userEvent.click(screen.getByRole("tab", { name: tab }));
}

describe("settings tabs", () => {
  it("shows every tab to an administrator", async () => {
    setup();
    await openSettings();
    expect(screen.getAllByRole("tab").map((t) => t.textContent)).toEqual(["Organization", "Entities", "Users", "Roles & permissions"]);
  });

  it("hides tabs the user has no permission for", async () => {
    setup(makeUser({ permissions: VIEWER_PERMISSIONS, roles: ["viewer"] }));
    await openSettings();
    expect(screen.getAllByRole("tab").map((t) => t.textContent)).toEqual(["Organization", "Entities"]);
  });

  it("is honest about settings that are not built yet", async () => {
    setup();
    await openSettings();
    expect(screen.getByText("Not yet available")).toBeInTheDocument();
    expect(screen.getByText("API configuration")).toBeInTheDocument();
  });
});

describe("organization tab", () => {
  it("lets administrators rename the organization", async () => {
    const fetchMock = setup(makeUser(), { "PATCH /api/v1/tenant": { ...TENANT, name: "Acme Global" } });
    await openSettings();
    const input = await screen.findByLabelText("Organization name");
    await userEvent.clear(input);
    await userEvent.type(input, "Acme Global");
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));
    expect(await screen.findByText("Organization name saved.")).toBeInTheDocument();
    expect(fetchMock.called("PATCH", "/api/v1/tenant")[0].body).toEqual({ name: "Acme Global" });
  });

  it("validates the name", async () => {
    const fetchMock = setup();
    await openSettings();
    const input = await screen.findByLabelText("Organization name");
    await userEvent.clear(input);
    await userEvent.type(input, "A");
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));
    expect(await screen.findByText("Enter at least 2 characters")).toBeInTheDocument();
    expect(fetchMock.called("PATCH", "/api/v1/tenant")).toHaveLength(0);
  });

  it("is read-only for users without the settings permission", async () => {
    setup(makeUser({ permissions: VIEWER_PERMISSIONS, roles: ["viewer"] }));
    await openSettings();
    expect(await screen.findByText("Only administrators can change organization settings.")).toBeInTheDocument();
    expect(screen.queryByLabelText("Organization name")).not.toBeInTheDocument();
  });
});

describe("entities tab", () => {
  it("lists entities", async () => {
    setup();
    await openSettings("Entities");
    expect(await screen.findByText("Acme Group")).toBeInTheDocument();
  });

  it("validates the country code and creates an entity", async () => {
    const fetchMock = setup(makeUser(), { "POST /api/v1/entities": respond(201, { ...ENTITY, id: "entity-2", name: "Acme Europe" }) });
    await openSettings("Entities");
    await userEvent.click(await screen.findByRole("button", { name: /add entity/i }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.type(within(dialog).getByLabelText("Name"), "Acme Europe");
    await userEvent.type(within(dialog).getByLabelText("Country code"), "1");
    await userEvent.click(within(dialog).getByRole("button", { name: "Add entity" }));
    expect(await within(dialog).findByText(/two-letter country code/i)).toBeInTheDocument();
    await userEvent.clear(within(dialog).getByLabelText("Country code"));
    await userEvent.type(within(dialog).getByLabelText("Country code"), "de");
    await userEvent.click(within(dialog).getByRole("button", { name: "Add entity" }));
    await waitFor(() => expect(fetchMock.called("POST", "/api/v1/entities")).toHaveLength(1));
    expect(fetchMock.called("POST", "/api/v1/entities")[0].body).toMatchObject({ name: "Acme Europe", country_code: "DE", legal_name: null, parent_entity_id: null });
  });

  it("hides the add button without the manage permission", async () => {
    setup(makeUser({ permissions: VIEWER_PERMISSIONS, roles: ["viewer"] }));
    await openSettings("Entities");
    await screen.findByText("Acme Group");
    expect(screen.queryByRole("button", { name: /add entity/i })).not.toBeInTheDocument();
  });
});

describe("users tab", () => {
  it("lists users with role badges", async () => {
    setup();
    await openSettings("Users");
    const row = (await screen.findByText("Ben Analyst")).closest("tr");
    expect(within(row).getByText("Analyst")).toBeInTheDocument();
    expect(within(row).getByText("Active")).toBeInTheDocument();
  });

  it("creates a user, requiring a role and a strong password, and never offering the supplier role", async () => {
    const fetchMock = setup(makeUser(), { "POST /api/v1/users": respond(201, { ...USERS[1], id: "user-3" }) });
    await openSettings("Users");
    await userEvent.click(await screen.findByRole("button", { name: /add user/i }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).queryByLabelText(/supplier/i)).not.toBeInTheDocument();
    await userEvent.type(within(dialog).getByLabelText("Full name"), "Cleo Viewer");
    await userEvent.type(within(dialog).getByLabelText("Email"), "cleo@acme.example");
    await userEvent.type(within(dialog).getByLabelText("Initial password"), "weak");
    await userEvent.click(within(dialog).getByRole("button", { name: "Add user" }));
    expect(await within(dialog).findByText(/12 or more characters/i)).toBeInTheDocument();
    expect(await within(dialog).findByText("Select at least one role")).toBeInTheDocument();
    expect(fetchMock.called("POST", "/api/v1/users")).toHaveLength(0);

    await userEvent.clear(within(dialog).getByLabelText("Initial password"));
    await userEvent.type(within(dialog).getByLabelText("Initial password"), "Str0ng-Passw0rd!x");
    await userEvent.click(within(dialog).getByLabelText(/Analyst/));
    await userEvent.click(within(dialog).getByRole("button", { name: "Add user" }));
    await waitFor(() => expect(fetchMock.called("POST", "/api/v1/users")).toHaveLength(1));
    expect(fetchMock.called("POST", "/api/v1/users")[0].body).toEqual({
      full_name: "Cleo Viewer", email: "cleo@acme.example", password: "Str0ng-Passw0rd!x", role_names: ["analyst"],
    });
  });

  it("asks for confirmation before deactivating a user", async () => {
    const fetchMock = setup(makeUser(), { "PATCH /api/v1/users/user-2": { ...USERS[1], is_active: false } });
    await openSettings("Users");
    const row = (await screen.findByText("Ben Analyst")).closest("tr");
    await userEvent.click(within(row).getByRole("button", { name: "Deactivate" }));
    expect(await screen.findByText(/no longer be able to sign in/i)).toBeInTheDocument();
    expect(fetchMock.called("PATCH", "/api/v1/users/user-2")).toHaveLength(0);
    await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Deactivate" }));
    await waitFor(() => expect(fetchMock.called("PATCH", "/api/v1/users/user-2")).toHaveLength(1));
    expect(fetchMock.called("PATCH", "/api/v1/users/user-2")[0].body).toEqual({ is_active: false });
  });

  it("does not let users deactivate their own account", async () => {
    setup();
    await openSettings("Users");
    const row = (await screen.findByText("Ava Admin")).closest("tr");
    expect(within(row).getByRole("button", { name: "Deactivate" })).toBeDisabled();
  });

  it("replaces a user's roles", async () => {
    const fetchMock = setup(makeUser(), { "PUT /api/v1/users/user-2/roles": { ...USERS[1], roles: ["administrator"] } });
    await openSettings("Users");
    const row = (await screen.findByText("Ben Analyst")).closest("tr");
    await userEvent.click(within(row).getByRole("button", { name: "Edit roles" }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByLabelText(/Administrator/));
    await userEvent.click(within(dialog).getByLabelText(/Analyst/));
    await userEvent.click(within(dialog).getByRole("button", { name: "Save roles" }));
    await waitFor(() => expect(fetchMock.called("PUT", "/api/v1/users/user-2/roles")).toHaveLength(1));
    expect(fetchMock.called("PUT", "/api/v1/users/user-2/roles")[0].body).toEqual({ role_names: ["administrator"] });
  });

  it("shows no management controls to read-only users", async () => {
    setup(makeUser({ permissions: [...VIEWER_PERMISSIONS, "users:read"], roles: ["auditor"] }));
    await openSettings("Users");
    await screen.findByText("Ben Analyst");
    expect(screen.queryByRole("button", { name: /add user/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Deactivate" })).not.toBeInTheDocument();
  });
});

describe("roles tab", () => {
  it("shows system roles as read-only", async () => {
    setup();
    await openSettings("Roles & permissions");
    await userEvent.click(await screen.findByText("Analyst"));
    const drawer = await screen.findByRole("dialog");
    expect(within(drawer).getByText(/System roles are read-only/)).toBeInTheDocument();
    expect(within(drawer).getByLabelText(/periods:read/)).toBeDisabled();
    expect(within(drawer).queryByRole("button", { name: "Save permissions" })).not.toBeInTheDocument();
  });

  it("lets administrators edit a custom role", async () => {
    const fetchMock = setup(makeUser(), { "PUT /api/v1/roles/r4/permissions": { ...ROLES[3], permissions: ["periods:read", "periods:write"] } });
    await openSettings("Roles & permissions");
    await userEvent.click(await screen.findByText("Data steward"));
    const drawer = await screen.findByRole("dialog");
    await userEvent.click(within(drawer).getByLabelText(/periods:write/));
    await userEvent.click(within(drawer).getByRole("button", { name: "Save permissions" }));
    expect(await within(drawer).findByText("Permissions saved.")).toBeInTheDocument();
    expect(fetchMock.called("PUT", "/api/v1/roles/r4/permissions")[0].body).toEqual({ permissions: ["periods:read", "periods:write"] });
  });

  it("validates and creates a custom role", async () => {
    const fetchMock = setup(makeUser(), { "POST /api/v1/roles": respond(201, { id: "r5", name: "reviewer", description: null, is_system: false, permissions: ["periods:read"] }) });
    await openSettings("Roles & permissions");
    await userEvent.click(await screen.findByRole("button", { name: /create role/i }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.type(within(dialog).getByLabelText("Role name"), "Bad Name!");
    await userEvent.click(within(dialog).getByRole("button", { name: "Create role" }));
    expect(await within(dialog).findByText(/lowercase letters, digits and underscores/i)).toBeInTheDocument();
    await userEvent.clear(within(dialog).getByLabelText("Role name"));
    await userEvent.type(within(dialog).getByLabelText("Role name"), "reviewer");
    await userEvent.click(within(dialog).getByLabelText(/periods:read/));
    await userEvent.click(within(dialog).getByRole("button", { name: "Create role" }));
    await waitFor(() => expect(fetchMock.called("POST", "/api/v1/roles")).toHaveLength(1));
    expect(fetchMock.called("POST", "/api/v1/roles")[0].body).toEqual({ name: "reviewer", description: null, permissions: ["periods:read"] });
  });
});
