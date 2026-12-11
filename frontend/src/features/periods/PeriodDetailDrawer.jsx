import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check } from "lucide-react";
import { useState } from "react";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { InlineAlert } from "@/components/common/InlineAlert";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/button";
import { Drawer } from "@/components/ui/drawer";
import { cn } from "@/lib/utils";
import { transitionPeriod } from "@/services/organizationApi";
import { humanize } from "@/utils/format";
import { LIFECYCLE, transitionAction } from "@/features/periods/periodStatus";

function Detail({ label, children }) {
  return (
    <div className="grid grid-cols-3 gap-2 py-2 text-sm">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="col-span-2">{children}</dd>
    </div>
  );
}

export function PeriodDetailDrawer({ period, entityName, onClose }) {
  const queryClient = useQueryClient();
  const [pending, setPending] = useState(null); // target status awaiting confirmation
  const [error, setError] = useState(null);

  const mutation = useMutation({
    mutationFn: (target) => transitionPeriod(period.id, target),
    onSuccess: () => {
      setPending(null);
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["periods"] });
    },
    onError: (err) => {
      setPending(null);
      setError(err.message);
    },
  });

  if (!period) return null;
  const currentIndex = LIFECYCLE.indexOf(period.status);
  const confirmAction = pending ? transitionAction(period.status, pending) : null;

  return (
    <>
      <Drawer
        open
        onOpenChange={(open) => !open && onClose()}
        title={period.name}
        description={`${entityName ?? "Reporting entity"}, fiscal year ${period.fiscal_year}`}
      >
        <div className="space-y-6">
          {error ? <InlineAlert>{error}</InlineAlert> : null}

          <section aria-label="Lifecycle">
            <h3 className="mb-3 text-sm font-semibold">Lifecycle</h3>
            <ol className="space-y-2">
              {LIFECYCLE.map((step, index) => {
                const done = index < currentIndex;
                const current = index === currentIndex;
                return (
                  <li key={step} aria-current={current ? "step" : undefined} className="flex items-center gap-3 text-sm">
                    <span
                      className={cn(
                        "flex size-6 items-center justify-center rounded-full border text-xs",
                        done && "border-primary bg-primary text-primary-foreground",
                        current && "border-primary bg-primary-soft font-semibold text-primary",
                        !done && !current && "border-border text-muted-foreground",
                      )}
                    >
                      {done ? <Check className="size-3.5" aria-hidden="true" /> : index + 1}
                    </span>
                    <span className={cn(current ? "font-semibold" : "text-muted-foreground")}>{humanize(step)}</span>
                  </li>
                );
              })}
            </ol>
          </section>

          <dl className="divide-y divide-border">
            <Detail label="Status"><StatusBadge status={period.status} /></Detail>
            <Detail label="Calculation"><StatusBadge status={period.calculation_status} /></Detail>
            <Detail label="Approval"><StatusBadge status={period.approval_status} /></Detail>
            <Detail label="Dates">{period.start_date} to {period.end_date}</Detail>
            <Detail label="Consolidation">{humanize(period.consolidation_approach)}</Detail>
            {period.locked_at ? <Detail label="Locked">{new Date(period.locked_at).toLocaleString()}</Detail> : null}
          </dl>

          <section aria-label="Actions">
            <h3 className="mb-3 text-sm font-semibold">Actions</h3>
            {period.allowed_next_statuses.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                {period.status === "locked"
                  ? "This period is locked. Corrections are made as restatements."
                  : "No actions are available to you at this stage."}
              </p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {period.allowed_next_statuses.map((target) => {
                  const action = transitionAction(period.status, target);
                  return (
                    <Button key={target} variant={action.destructive ? "outline" : "default"} onClick={() => setPending(target)}>
                      {action.label}
                    </Button>
                  );
                })}
              </div>
            )}
          </section>
        </div>
      </Drawer>
      {confirmAction ? (
        <ConfirmDialog
          open
          onOpenChange={(open) => !open && setPending(null)}
          title={confirmAction.label}
          description={confirmAction.description}
          confirmLabel={confirmAction.label}
          destructive={confirmAction.destructive}
          isLoading={mutation.isPending}
          onConfirm={() => mutation.mutate(pending)}
        />
      ) : null}
    </>
  );
}
