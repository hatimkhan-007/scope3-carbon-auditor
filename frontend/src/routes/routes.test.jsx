import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { routes } from "@/routes";
import { mockApi, renderRoutes, signedIn } from "@/test/utils";

beforeEach(() => {
  mockApi(signedIn());
});

describe("application routes", () => {
  it("redirects the root path to the overview", async () => {
    renderRoutes(routes, ["/"]);
    expect(await screen.findByRole("heading", { level: 1, name: "Overview" })).toBeInTheDocument();
  });

  it("renders all 13 navigation links in the sidebar", async () => {
    renderRoutes(routes, ["/overview"]);
    const nav = await screen.findByRole("navigation", { name: "Main navigation" });
    expect(within(nav).getAllByRole("link")).toHaveLength(13);
  });

  it("navigates between modules from the sidebar", async () => {
    renderRoutes(routes, ["/overview"]);
    const nav = await screen.findByRole("navigation", { name: "Main navigation" });
    await userEvent.click(within(nav).getByRole("link", { name: "Suppliers" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Suppliers" })).toBeInTheDocument();
    expect(screen.getByText(/not implemented yet/i)).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Breadcrumb" })).toHaveTextContent("Suppliers");
  });

  it("serves real pages for the implemented modules instead of the placeholder", async () => {
    renderRoutes(routes, ["/reporting-periods"]);
    expect(await screen.findByRole("heading", { level: 1, name: "Reporting Periods" })).toBeInTheDocument();
    expect(screen.queryByText(/not implemented yet/i)).not.toBeInTheDocument();
  });

  it("shows a not found page for unknown routes", async () => {
    renderRoutes(routes, ["/does-not-exist"]);
    expect(await screen.findByText("Page not found")).toBeInTheDocument();
  });

  it("global search navigates to a matching module", async () => {
    renderRoutes(routes, ["/overview"]);
    await userEvent.type(await screen.findByLabelText("Search modules"), "audit{Enter}");
    expect(await screen.findByRole("heading", { level: 1, name: "Audit Trail" })).toBeInTheDocument();
  });
});
