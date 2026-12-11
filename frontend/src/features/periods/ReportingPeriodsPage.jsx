import { useQuery } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { DataTable } from "@/components/common/DataTable";
import { FilterBar } from "@/components/common/filters";
import { InlineAlert } from "@/components/common/InlineAlert";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/states";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Can } from "@/features/auth/Can";
import { useAuth } from "@/features/auth/AuthContext";
import { PeriodDetailDrawer } from "@/features/periods/PeriodDetailDrawer";
import { PeriodFormDialog } from "@/features/periods/PeriodFormDialog";
import { LIFECYCLE } from "@/features/periods/periodStatus";
import { listEntities, listPeriods } from "@/services/organizationApi";
import { humanize } from "@/utils/format";

const PAGE_SIZE = 10;

export function ReportingPeriodsPage() {
  const { can } = useAuth();
  const [filters, setFilters] = useState({ fiscal_year: "", status: "", entity_id: "" });
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);
  const [selectedId, setSelectedId] = useState(null);
  const [notice, setNotice] = useState(null);

  const canRead = can("periods:read");
  const periods = useQuery({
    queryKey: ["periods", filters, page],
    queryFn: () => listPeriods({ ...filters, page, page_size: PAGE_SIZE }),
    enabled: canRead,
  });
  const entities = useQuery({
    queryKey: ["entities", "all"],
    queryFn: () => listEntities({ page_size: 100 }),
    enabled: can("entities:read"),
  });

  const entityName = (id) => entities.data?.items.find((e) => e.id === id)?.name ?? "Unknown entity";
  const setFilter = (key, value) => {
    setFilters((current) => ({ ...current, [key]: value }));
    setPage(1);
  };

  const columns = [
    { key: "name", header: "Period", cell: (row) => <span className="font-medium">{row.name}</span> },
    { key: "entity", header: "Entity", cell: (row) => entityName(row.entity_id) },
    { key: "fiscal_year", header: "Fiscal year" },
    { key: "dates", header: "Dates", cell: (row) => `${row.start_date} to ${row.end_date}` },
    { key: "status", header: "Status", cell: (row) => <StatusBadge status={row.status} /> },
    { key: "calculation", header: "Calculation", cell: (row) => <StatusBadge status={row.calculation_status} /> },
    { key: "approval", header: "Approval", cell: (row) => <StatusBadge status={row.approval_status} /> },
  ];

  const selected = periods.data?.items.find((p) => p.id === selectedId);

  return (
    <>
      <PageHeader
        title="Reporting Periods"
        description="Create reporting periods and move them through the lifecycle from draft to locked."
        actions={
          <Can permission="periods:write">
            <Button onClick={() => setCreating(true)}>
              <Plus /> Create period
            </Button>
          </Can>
        }
      />
      {notice ? <InlineAlert variant="success" className="mb-4">{notice}</InlineAlert> : null}

      {!canRead ? (
        <EmptyState title="You do not have access to reporting periods" description="Ask an administrator for the periods:read permission." />
      ) : (
        <div className="rounded-card border border-border bg-card shadow-card">
          <div className="border-b border-border p-4">
            <FilterBar>
              <label className="flex items-center gap-2 text-sm text-muted-foreground">
                Fiscal year
                <Input
                  type="number"
                  aria-label="Filter by fiscal year"
                  className="w-28"
                  value={filters.fiscal_year}
                  onChange={(e) => setFilter("fiscal_year", e.target.value)}
                />
              </label>
              <label className="flex items-center gap-2 text-sm text-muted-foreground">
                Status
                <Select aria-label="Filter by status" className="w-44" value={filters.status} onChange={(e) => setFilter("status", e.target.value)}>
                  <option value="">All statuses</option>
                  {LIFECYCLE.map((status) => (
                    <option key={status} value={status}>
                      {humanize(status)}
                    </option>
                  ))}
                </Select>
              </label>
              {entities.data ? (
                <label className="flex items-center gap-2 text-sm text-muted-foreground">
                  Entity
                  <Select aria-label="Filter by entity" className="w-52" value={filters.entity_id} onChange={(e) => setFilter("entity_id", e.target.value)}>
                    <option value="">All entities</option>
                    {entities.data.items.map((entity) => (
                      <option key={entity.id} value={entity.id}>
                        {entity.name}
                      </option>
                    ))}
                  </Select>
                </label>
              ) : null}
            </FilterBar>
          </div>
          <DataTable
            columns={columns}
            rows={periods.data?.items ?? []}
            rowKey={(row) => row.id}
            isLoading={periods.isLoading}
            error={periods.error}
            onRetry={() => periods.refetch()}
            emptyTitle="No reporting periods found"
            emptyDescription="Create a reporting period to start collecting data, or adjust the filters."
            onRowClick={(row) => setSelectedId(row.id)}
            pagination={
              periods.data
                ? { page, pageSize: PAGE_SIZE, total: periods.data.total, onPageChange: setPage }
                : undefined
            }
          />
        </div>
      )}

      <PeriodFormDialog
        open={creating}
        onOpenChange={setCreating}
        onCreated={(period) => setNotice(`Reporting period ${period.name} created.`)}
      />
      {selected ? (
        <PeriodDetailDrawer period={selected} entityName={entityName(selected.entity_id)} onClose={() => setSelectedId(null)} />
      ) : null}
    </>
  );
}
