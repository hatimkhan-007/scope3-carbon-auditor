import { render, screen } from "@testing-library/react";
import { StatusBadge } from "@/components/common/StatusBadge";

describe("StatusBadge", () => {
  it("humanizes the status text", () => {
    render(<StatusBadge status="pending_review" />);
    expect(screen.getByText("Pending review")).toBeInTheDocument();
  });

  it("falls back to a neutral style for unknown statuses", () => {
    render(<StatusBadge status="something_else" />);
    expect(screen.getByText("Something else")).toHaveClass("bg-muted");
  });

  it("uses a danger style for failures", () => {
    render(<StatusBadge status="failed" />);
    expect(screen.getByText("Failed")).toHaveClass("bg-danger-soft");
  });
});
