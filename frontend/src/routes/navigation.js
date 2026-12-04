import {
  CalendarRange,
  CircleCheckBig,
  ClipboardList,
  DatabaseZap,
  FlaskConical,
  FileText,
  Calculator,
  Layers,
  LayoutDashboard,
  ScrollText,
  Settings,
  Truck,
  TriangleAlert,
} from "lucide-react";

export const NAV_ITEMS = [
  {
    key: "overview", label: "Overview", path: "/overview", icon: LayoutDashboard, phase: 4,
    description: "Executive dashboard for Scope 3 emissions, data quality and reporting status.",
    planned: ["KPI cards from backend APIs", "Emissions by category and trend charts", "Top suppliers and data quality distribution"],
  },
  {
    key: "inventory", label: "Emissions Inventory", path: "/inventory", icon: ClipboardList, phase: 4,
    description: "Search, filter and review every activity record with its emission factor and lineage.",
    planned: ["Filter by period, supplier, category, method and status", "Record detail and calculation lineage", "Pagination and sorting"],
  },
  {
    key: "categories", label: "Scope 3 Categories", path: "/categories", icon: Layers, phase: 4,
    description: "All 15 GHG Protocol Scope 3 categories with totals, data quality and missing-data indicators.",
    planned: ["Upstream categories 1 to 8 and downstream categories 9 to 15", "Primary data percentage per category", "Associated suppliers and records"],
  },
  {
    key: "data-sources", label: "Data Sources", path: "/data-sources", icon: DatabaseZap, phase: 4,
    description: "Upload CSV and Excel files, map source fields and review import results.",
    planned: ["Upload history and import status", "Field mapping to the canonical schema", "Rejected records routed to exceptions"],
  },
  {
    key: "suppliers", label: "Suppliers", path: "/suppliers", icon: Truck, phase: 4,
    description: "Supplier directory, profiles, emissions, evidence and submission status.",
    planned: ["Supplier contribution ranking", "Supplier-specific emission factors", "Evidence documents and audit history"],
  },
  {
    key: "emission-factors", label: "Emission Factors", path: "/emission-factors", icon: FlaskConical, phase: 4,
    description: "Versioned emission factor library with approval status and source references.",
    planned: ["Factor search and versioning", "Approval workflow for factors", "Seven-level selection priority"],
  },
  {
    key: "calculations", label: "Calculations", path: "/calculations", icon: Calculator, phase: 5,
    description: "Run, review and compare calculations with full lineage.",
    planned: ["Activity, spend and distance-based methods", "Recalculation with versioned results", "Failed calculation review"],
  },
  {
    key: "exceptions", label: "Exceptions", path: "/exceptions", icon: TriangleAlert, phase: 6,
    description: "Queue of validation and mapping problems awaiting analyst resolution.",
    planned: ["Severity, status and assignment", "Resolution notes and reprocessing", "Unresolved material errors kept out of approved results"],
  },
  {
    key: "approvals", label: "Approvals", path: "/approvals", icon: CircleCheckBig, phase: 6,
    description: "Review and approval workflow for calculations and reporting periods.",
    planned: ["Role-restricted approve and reject", "Approval comments and history", "Submit results for review"],
  },
  {
    key: "audit-trail", label: "Audit Trail", path: "/audit-trail", icon: ScrollText, phase: 6,
    description: "Append-only history of every material action in the system.",
    planned: ["Actor, role, before and after values", "Calculation and factor versions", "Tamper-evident event hashes"],
  },
  {
    key: "reports", label: "Reports & Disclosures", path: "/reports", icon: FileText, phase: 7,
    description: "System-generated reports and CSRD and SB 253 workflow outputs.",
    planned: ["CSV, Excel, PDF and JSON exports", "Exclusion register and evidence package", "Clear separation from legally validated disclosures"],
  },
  {
    key: "reporting-periods", label: "Reporting Periods", path: "/reporting-periods", icon: CalendarRange, phase: 3,
    description: "Create and manage reporting periods and their lifecycle, up to locking.",
    planned: ["Draft to locked lifecycle", "Inventory snapshot on lock", "Versioned restatements after lock"],
  },
  {
    key: "settings", label: "Settings", path: "/settings", icon: Settings, phase: 3,
    description: "Organization, entities, users, roles and permissions.",
    planned: ["Entity and user management", "Role and permission management", "Audit and reporting preferences"],
  },
];

export const NAV_BY_KEY = Object.fromEntries(NAV_ITEMS.map((item) => [item.key, item]));

