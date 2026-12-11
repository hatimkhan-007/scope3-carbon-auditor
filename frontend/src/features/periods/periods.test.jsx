import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { routes } from "@/routes";
import { ENTITY, makePeriod, makeUser, mockApi, page, renderRoutes, respond, signedIn, VIEWER_PERMISSIONS } from "@/test/utils";

function setup(periods = [makePeriod()], { user = makeUser(), extra = {} } = {}) {
  return mockApi(
    signedIn(user, {
      "GET /api/v1/reporting-periods": page(periods),
      "GET /api/v1/entities": page([ENTITY]),
      ...extra,
    }),
  );
}

async function openPage() {
  renderRoutes(routes, ["/reporting-periods"]);
  return screen.findByRole("heading", { level: 1, name: "Reporting Periods" });
}

describe("reporting periods list", () => {
  it("shows periods with entity names and status badges", async () => {
    setup([makePeriod(), makePeriod({ id: "p2", name: "FY2025", fiscal_year: 2025, status: "locked", approval_status: "approved" })]);
    await openPage();
    const row = (await screen.findByText("FY2026")).closest("tr");
    expect(within(row).getByText("Acme Group")).toBeInTheDocument();
    expect(within(row).getByText("Draft")).toBeInTheDocument();
    expect(within(screen.getByText("FY2025").closest("tr")).getByText("Locked")).toBeInTheDocument();
  });

  it("shows an empty state", async () => {
    setup([]);
    await openPage();
    expect(await screen.findByText("No reporting periods found")).toBeInTheDocument();
  });

  it("shows an error with a retry that refetches", async () => {
    let calls = 0;
    const fetchMock = setup([], { extra: { "GET /api/v1/reporting-periods": () => (++calls === 1 ? respond(500, { error: { code: "internal_error", message: "Database is down", details: null } }) : page([makePeriod()])) } });
    await openPage();
    expect(await screen.findByRole("alert")).toHaveTextContent("Database is down");
    await userEvent.click(screen.getByRole("button", { name: /retry/i }));
    expect(await screen.findByText("FY2026")).toBeInTheDocument();
    expect(fetchMock.called("GET", "/api/v1/reporting-periods").length).toBeGreaterThanOrEqual(2);
  });

  it("sends filters to the API", async () => {
    const fetchMock = setup();
    await openPage();
    await screen.findByText("FY2026");
    await userEvent.selectOptions(screen.getByLabelText("Filter by status"), "locked");
    await waitFor(() => expect(fetchMock.called("GET", "/api/v1/reporting-periods").at(-1).params.get("status")).toBe("locked"));
    await userEvent.type(screen.getByLabelText("Filter by fiscal year"), "2025");
    await waitFor(() => expect(fetchMock.called("GET", "/api/v1/reporting-periods").at(-1).params.get("fiscal_year")).toBe("2025"));
  });

  it("hides the create button without the write permission", async () => {
    setup([makePeriod()], { user: makeUser({ permissions: VIEWER_PERMISSIONS, roles: ["viewer"] }) });
    await openPage();
    await screen.findByText("FY2026");
    expect(screen.queryByRole("button", { name: /create period/i })).not.toBeInTheDocument();
  });

  it("explains missing access instead of calling the API", async () => {
    const fetchMock = setup([], { user: makeUser({ permissions: ["dashboard:read"], roles: ["supplier"] }) });
    await openPage();
    expect(await screen.findByText("You do not have access to reporting periods")).toBeInTheDocument();
    expect(fetchMock.called("GET", "/api/v1/reporting-periods")).toHaveLength(0);
  });
});

describe("create reporting period", () => {
  async function openDialog() {
    await openPage();
    await userEvent.click(await screen.findByRole("button", { name: /create period/i }));
    return screen.findByRole("dialog");
  }

  it("validates required fields and date order before submitting", async () => {
    const fetchMock = setup();
    const dialog = await openDialog();
    await userEvent.click(within(dialog).getByRole("button", { name: "Create period" }));
    expect(await within(dialog).findByText("Select a reporting entity")).toBeInTheDocument();
    await userEvent.selectOptions(within(dialog).getByLabelText("Reporting entity"), "entity-1");
    const end = within(dialog).getByLabelText("End date");
    await userEvent.clear(end);
    await userEvent.type(end, "2020-01-01");
    await userEvent.click(within(dialog).getByRole("button", { name: "Create period" }));
    expect(await within(dialog).findByText("End date must be after the start date")).toBeInTheDocument();
    expect(fetchMock.called("POST", "/api/v1/reporting-periods")).toHaveLength(0);
  });

  it("creates the period and confirms success", async () => {
    const created = makePeriod({ id: "p-new", name: "FY2027", fiscal_year: 2027 });
    const fetchMock = setup([], { extra: { "POST /api/v1/reporting-periods": respond(201, created) } });
    const dialog = await openDialog();
    await userEvent.selectOptions(within(dialog).getByLabelText("Reporting entity"), "entity-1");
    const year = within(dialog).getByLabelText("Fiscal year");
    await userEvent.clear(year);
    await userEvent.type(year, "2027");
    await userEvent.click(within(dialog).getByRole("button", { name: "Create period" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Reporting period FY2027 created.");
    const body = fetchMock.called("POST", "/api/v1/reporting-periods")[0].body;
    expect(body).toMatchObject({ entity_id: "entity-1", fiscal_year: 2027, consolidation_approach: "operational_control" });
    expect(body.name).toBeUndefined();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("shows server-side errors inside the dialog", async () => {
    setup([], { extra: { "POST /api/v1/reporting-periods": respond(409, { error: { code: "conflict", message: "A reporting period for fiscal year 2026 already exists for this entity", details: null } }) } });
    const dialog = await openDialog();
    await userEvent.selectOptions(within(dialog).getByLabelText("Reporting entity"), "entity-1");
    await userEvent.click(within(dialog).getByRole("button", { name: "Create period" }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("already exists");
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });
});

describe("period lifecycle actions", () => {
  it("moves a period forward after confirmation", async () => {
    const fetchMock = setup([makePeriod()], {
      extra: { "POST /api/v1/reporting-periods/period-1/transition": makePeriod({ status: "data_collection" }) },
    });
    await openPage();
    await userEvent.click(await screen.findByText("FY2026"));
    const drawer = await screen.findByRole("dialog");
    expect(within(drawer).getByRole("listitem", { current: "step" })).toHaveTextContent("Draft");
    await userEvent.click(within(drawer).getByRole("button", { name: "Start data collection" }));
    const confirm = await screen.findAllByRole("dialog");
    await userEvent.click(within(confirm.at(-1)).getByRole("button", { name: "Start data collection" }));
    await waitFor(() => expect(fetchMock.called("POST", "/api/v1/reporting-periods/period-1/transition")).toHaveLength(1));
    expect(fetchMock.called("POST", "/api/v1/reporting-periods/period-1/transition")[0].body.target_status).toBe("data_collection");
  });

  it("warns that locking is permanent and does nothing until confirmed", async () => {
    const fetchMock = setup([makePeriod({ status: "approved", allowed_next_statuses: ["locked"] })]);
    await openPage();
    await userEvent.click(await screen.findByText("FY2026"));
    await userEvent.click(await screen.findByRole("button", { name: "Lock period" }));
    expect(await screen.findByText(/cannot be undone/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(fetchMock.called("POST", "/api/v1/reporting-periods/period-1/transition")).toHaveLength(0);
  });

  it("shows only the actions the backend allows for this user", async () => {
    setup([makePeriod({ status: "pending_review", allowed_next_statuses: [] })], { user: makeUser({ permissions: [...VIEWER_PERMISSIONS, "periods:write"], roles: ["analyst"] }) });
    await openPage();
    await userEvent.click(await screen.findByText("FY2026"));
    const drawer = await screen.findByRole("dialog");
    expect(within(drawer).getByText("No actions are available to you at this stage.")).toBeInTheDocument();
    expect(within(drawer).queryByRole("button", { name: /approve/i })).not.toBeInTheDocument();
  });

  it("explains that locked periods are corrected with restatements", async () => {
    setup([makePeriod({ status: "locked", allowed_next_statuses: [], locked_at: "2026-06-01T10:00:00Z" })]);
    await openPage();
    await userEvent.click(await screen.findByText("FY2026"));
    expect(await screen.findByText(/corrections are made as restatements/i)).toBeInTheDocument();
  });

  it("reports a rejected transition", async () => {
    setup([makePeriod()], { extra: { "POST /api/v1/reporting-periods/period-1/transition": respond(409, { error: { code: "conflict", message: "Cannot move a period from draft to approved.", details: null } }) } });
    await openPage();
    await userEvent.click(await screen.findByText("FY2026"));
    await userEvent.click(await screen.findByRole("button", { name: "Start data collection" }));
    const dialogs = await screen.findAllByRole("dialog");
    await userEvent.click(within(dialogs.at(-1)).getByRole("button", { name: "Start data collection" }));
    expect(await screen.findByText("Cannot move a period from draft to approved.")).toBeInTheDocument();
  });
});
