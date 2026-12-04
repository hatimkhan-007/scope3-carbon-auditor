import { NAV_ITEMS } from "@/routes/navigation";

describe("navigation", () => {
  it("defines the 13 required modules in order", () => {
    expect(NAV_ITEMS.map((item) => item.label)).toEqual([
      "Overview", "Emissions Inventory", "Scope 3 Categories", "Data Sources", "Suppliers",
      "Emission Factors", "Calculations", "Exceptions", "Approvals", "Audit Trail",
      "Reports & Disclosures", "Reporting Periods", "Settings",
    ]);
  });

  it("uses unique keys and paths", () => {
    expect(new Set(NAV_ITEMS.map((i) => i.key)).size).toBe(NAV_ITEMS.length);
    expect(new Set(NAV_ITEMS.map((i) => i.path)).size).toBe(NAV_ITEMS.length);
  });
});
