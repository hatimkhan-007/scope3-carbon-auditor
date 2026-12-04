import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { routes } from "@/routes";
import { mockFetchJson, renderRoutes } from "@/test/utils";

beforeEach(() => {
  mockFetchJson({ status: "ok", version: "0.1.0", environment: "test", database: { connected: true, engine: "PostgreSQL" } });
});
afterEach(() => vi.unstubAllGlobals());

describe("application routes", () => {
  it("redirects the root path to the overview", async () => {
    renderRoutes(routes, ["/"]);
    expect(await screen.findByRole("heading", { level: 1, name: "Overview" })).toBeInTheDocument();
  });

  it("renders all 13 navigation links in the sidebar", () => {
    renderRoutes(routes, ["/overview"]);
    const nav = screen.getByRole("navigation", { name: "Main navigation" });
    expect(within(nav).getAllByRole("link")).toHaveLength(13);
  });

  it("navigates between modules from the sidebar", async () => {
    renderRoutes(routes, ["/overview"]);
    const nav = screen.getByRole("navigation", { name: "Main navigation" });
    await userEvent.click(within(nav).getByRole("link", { name: "Suppliers" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Suppliers" })).toBeInTheDocument();
    expect(screen.getByText(/not implemented yet/i)).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Breadcrumb" })).toHaveTextContent("Suppliers");
  });

  it("shows a not found page for unknown routes", () => {
    renderRoutes(routes, ["/does-not-exist"]);
    expect(screen.getByText("Page not found")).toBeInTheDocument();
  });

  it("global search navigates to a matching module", async () => {
    renderRoutes(routes, ["/overview"]);
    await userEvent.type(screen.getByLabelText("Search modules"), "audit{Enter}");
    expect(await screen.findByRole("heading", { level: 1, name: "Audit Trail" })).toBeInTheDocument();
  });
});
