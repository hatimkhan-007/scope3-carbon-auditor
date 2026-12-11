import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { FormField } from "@/components/common/FormField";
import { InlineAlert } from "@/components/common/InlineAlert";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { createPeriod, listEntities } from "@/services/organizationApi";
import { humanize } from "@/utils/format";

const CONSOLIDATION = ["operational_control", "financial_control", "equity_share"];

export const periodSchema = z
  .object({
    entity_id: z.string().min(1, "Select a reporting entity"),
    name: z.string().max(150, "Use 150 characters or fewer").optional(),
    fiscal_year: z
      .number({ error: "Enter a fiscal year" })
      .int("Enter a whole year")
      .min(2000, "Fiscal year must be 2000 or later")
      .max(2100, "Fiscal year must be 2100 or earlier"),
    start_date: z.string().min(1, "Enter a start date"),
    end_date: z.string().min(1, "Enter an end date"),
    consolidation_approach: z.string().min(1),
  })
  .refine((data) => !data.start_date || !data.end_date || data.end_date > data.start_date, {
    path: ["end_date"],
    message: "End date must be after the start date",
  });

export function PeriodFormDialog({ open, onOpenChange, onCreated }) {
  const queryClient = useQueryClient();
  const [serverError, setServerError] = useState(null);
  const year = new Date().getFullYear();

  const entities = useQuery({
    queryKey: ["entities", "active"],
    queryFn: () => listEntities({ active_only: true, page_size: 100 }),
    enabled: open,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(periodSchema),
    defaultValues: {
      entity_id: "",
      name: "",
      fiscal_year: year,
      start_date: `${year}-01-01`,
      end_date: `${year}-12-31`,
      consolidation_approach: "operational_control",
    },
  });

  const mutation = useMutation({
    mutationFn: (values) => createPeriod({ ...values, name: values.name || undefined }),
    onSuccess: (period) => {
      queryClient.invalidateQueries({ queryKey: ["periods"] });
      reset();
      setServerError(null);
      onOpenChange(false);
      onCreated?.(period);
    },
    onError: (error) => setServerError(error.message),
  });

  const handleOpenChange = (next) => {
    if (!next) setServerError(null);
    onOpenChange(next);
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Create reporting period</DialogTitle>
          <DialogDescription>New periods start as a draft. Dates and consolidation can change until calculation.</DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit((values) => mutation.mutate(values))} noValidate className="space-y-4">
          {serverError ? <InlineAlert>{serverError}</InlineAlert> : null}
          <FormField label="Reporting entity" htmlFor="period-entity" error={errors.entity_id?.message}>
            <Select id="period-entity" {...register("entity_id")} disabled={entities.isLoading}>
              <option value="">{entities.isLoading ? "Loading entities" : "Select an entity"}</option>
              {entities.data?.items.map((entity) => (
                <option key={entity.id} value={entity.id}>
                  {entity.name}
                </option>
              ))}
            </Select>
          </FormField>
          <div className="grid grid-cols-2 gap-4">
            <FormField label="Fiscal year" htmlFor="period-year" error={errors.fiscal_year?.message}>
              <Input id="period-year" type="number" {...register("fiscal_year", { valueAsNumber: true })} />
            </FormField>
            <FormField label="Name (optional)" htmlFor="period-name" error={errors.name?.message} hint="Defaults to FY and the year">
              <Input id="period-name" {...register("name")} />
            </FormField>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <FormField label="Start date" htmlFor="period-start" error={errors.start_date?.message}>
              <Input id="period-start" type="date" {...register("start_date")} />
            </FormField>
            <FormField label="End date" htmlFor="period-end" error={errors.end_date?.message}>
              <Input id="period-end" type="date" {...register("end_date")} />
            </FormField>
          </div>
          <FormField label="Consolidation approach" htmlFor="period-consolidation">
            <Select id="period-consolidation" {...register("consolidation_approach")}>
              {CONSOLIDATION.map((value) => (
                <option key={value} value={value}>
                  {humanize(value)}
                </option>
              ))}
            </Select>
          </FormField>
          <DialogFooter>
            <Button variant="outline" onClick={() => handleOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? "Creating" : "Create period"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
