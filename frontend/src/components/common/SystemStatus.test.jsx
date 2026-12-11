import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SystemStatus } from "@/components/common/SystemStatus";
import { mockFetchJson, mockFetchNetworkFailure, renderWithProviders } from "@/test/utils";

afterEach(() => vi.unstubAllGlobals());

describe("SystemStatus", () => {
  it("shows backend status returned by the API", async () => {
    const fetchMock = mockFetchJson({
      status: "ok",
      version: "0.1.0",
      environment: "test",
      database: { connected: true, engine: "PostgreSQL" },
    });
    renderWithProviders(<SystemStatus />);
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(screen.getByText("0.1.0")).toBeInTheDocument();
    expect(String(fetchMock.mock.calls[0][0])).toContain("/api/v1/system/status");
  });

  it("shows a degraded database state", async () => {
    mockFetchJson({
      status: "degraded",
      version: "0.1.0",
      environment: "test",
      database: { connected: false, engine: "PostgreSQL" },
    });
    renderWithProviders(<SystemStatus />);
    expect(await screen.findByText("Degraded")).toBeInTheDocument();
    expect(screen.getByText("Error")).toBeInTheDocument();
  });

  it("shows an error state when the backend cannot be reached and allows retry", async () => {
    const fetchMock = mockFetchNetworkFailure();
    renderWithProviders(<SystemStatus />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/cannot reach the omniscope api/i);
    await userEvent.click(screen.getByRole("button", { name: /retry/i }));
    expect(fetchMock.mock.calls.length).toBeGreaterThanOrEqual(2);
  });

  it("surfaces the server error detail for failed responses", async () => {
    mockFetchJson({ detail: "Database unavailable" }, 503);
    renderWithProviders(<SystemStatus />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Database unavailable");
  });
});
