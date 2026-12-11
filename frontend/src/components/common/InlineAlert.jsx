import { CircleAlert, CircleCheckBig } from "lucide-react";
import { cn } from "@/lib/utils";

/** A message banner for form and action results. Errors are announced to screen readers. */
export function InlineAlert({ variant = "error", children, className }) {
  const isError = variant === "error";
  const Icon = isError ? CircleAlert : CircleCheckBig;
  return (
    <div
      role={isError ? "alert" : "status"}
      className={cn(
        "flex items-start gap-2 rounded-md px-3 py-2 text-sm",
        isError ? "bg-danger-soft text-danger" : "bg-success-soft text-success",
        className,
      )}
    >
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}
