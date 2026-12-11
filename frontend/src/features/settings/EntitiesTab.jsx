import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { DataTable } from "@/components/common/DataTable";
import { FormField } from "@/components/common/FormField";
import { InlineAlert } from "@/components/common/InlineAlert";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Can } from "@/features/auth/Can";
import { createEntity, listEntities } from "@/services/organizationApi";
import { humanize } from "@/utils/format";

const PAGE_SIZE = 10;

const schema = z.object({
  name: z.string().trim().min(2, "Enter at least 2 characters").max(150, "Use 150 characters or fewer"),
  legal_name: z.string().max(255, "Use 255 characters or fewer").optional(),
  country_code: z.string().regex(/^([A-Za-z]{2})?$/, "Use a two-letter country code, for example DE").optional(),
  parent_entity_id: z.string().optional(),
  consolidation_approach: z.string().min(1),
});

function EntityDialog({ open, onOpenChange, entities }) {
  const queryClient = useQueryClient();
  const [serverError, setServerError] = useState(null);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { name: "", legal_name: "", country_code: "", parent_entity_id: "", consolidation_approach: "operational_control" },
  });

  const mutation = useMutation({
    mutationFn: (values) =>
      createEntity({
        name: values.name,
        legal_name: values.legal_name || null,
        country_code: values.country_code ? values.country_code.toUpperCase() : null,
        parent_entity_id: values.parent_entity_id || null,
        consolidation_approach: values.consolidation_approach,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["entities"] });
      reset();
      setServerError(null);
      onOpenChange(false);
    },
    onError: (error) => setServerError(error.message),
  });

  return (
    <Dialog open={open} onOpenChange={(next) => { if (!next) setServerError(null); onOpenChange(next); }}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Add reporting entity</DialogTitle>
          <DialogDescription>Legal entities or groups that report emissions.</DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit((values) => mutation.mutate(values))} noValidate className="space-y-4">
          {serverError ? <InlineAlert>{serverError}</InlineAlert> : null}
          <FormField label="Name" htmlFor="entity-name" error={errors.name?.message}>
            <Input id="entity-name" {...register("name")} />
          </FormField>
          <FormField label="Legal name (optional)" htmlFor="entity-legal" error={errors.legal_name?.message}>
            <Input id="entity-legal" {...register("legal_name")} />
          </FormField>
          <div className="grid grid-cols-2 gap-4">
            <FormField label="Country code" htmlFor="entity-country" error={errors.country_code?.message}>
              <Input id="entity-country" maxLength={2} placeholder="DE" {...register("country_code")} />
            </FormField>
            <FormField label="Consolidation" htmlFor="entity-consolidation">
              <Select id="entity-consolidation" {...register("consolidation_approach")}>
                {["operational_control", "financial_control", "equity_share"].map((v) => (
                  <option key={v} value={v}>{humanize(v)}</option>
                ))}
              </Select>
            </FormField>
          </div>
          <FormField label="Parent entity (optional)" htmlFor="entity-parent">
            <Select id="entity-parent" {...register("parent_entity_id")}>
              <option value="">None</option>
              {entities.map((e) => (
                <option key={e.id} value={e.id}>{e.name}</option>
              ))}
            </Select>
          </FormField>
          <DialogFooter>
            <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
            <Button type="submit" disabled={mutation.isPending}>{mutation.isPending ? "Adding" : "Add entity"}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function EntitiesTab() {
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);
  const entities = useQuery({ queryKey: ["entities", "page", page], queryFn: () => listEntities({ page, page_size: PAGE_SIZE }) });
  const allEntities = useQuery({ queryKey: ["entities", "all"], queryFn: () => listEntities({ page_size: 100 }) });

  const columns = [
    { key: "name", header: "Name", cell: (row) => <span className="font-medium">{row.name}</span> },
    { key: "legal_name", header: "Legal name", cell: (row) => row.legal_name ?? "Not set" },
    { key: "country_code", header: "Country", cell: (row) => row.country_code ?? "Not set" },
    { key: "consolidation", header: "Consolidation", cell: (row) => humanize(row.consolidation_approach) },
    { key: "status", header: "Status", cell: (row) => <StatusBadge status={row.is_active ? "active" : "inactive"} /> },
  ];

  return (
    <div className="rounded-card border border-border bg-card shadow-card">
      <div className="flex items-center justify-between border-b border-border p-4">
        <h2 className="text-sm font-semibold">Reporting entities</h2>
        <Can permission="entities:manage">
          <Button size="sm" onClick={() => setCreating(true)}><Plus /> Add entity</Button>
        </Can>
      </div>
      <DataTable
        columns={columns}
        rows={entities.data?.items ?? []}
        rowKey={(row) => row.id}
        isLoading={entities.isLoading}
        error={entities.error}
        onRetry={() => entities.refetch()}
        emptyTitle="No reporting entities"
        pagination={entities.data ? { page, pageSize: PAGE_SIZE, total: entities.data.total, onPageChange: setPage } : undefined}
      />
      <EntityDialog open={creating} onOpenChange={setCreating} entities={allEntities.data?.items ?? []} />
    </div>
  );
}
