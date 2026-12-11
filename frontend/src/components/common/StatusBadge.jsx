import { Badge } from "@/components/ui/badge";
import { humanize } from "@/utils/format";

const STATUS_VARIANTS = {
  // positive
  approved: "success",
  calculated: "success",
  completed: "success",
  resolved: "success",
  published: "success",
  connected: "success",
  ok: "success",
  // in progress or waiting
  pending: "warning",
  pending_review: "warning",
  pending_approval: "warning",
  in_review: "warning",
  open: "warning",
  data_collection: "warning",
  requested: "warning",
  degraded: "warning",
  completed_with_errors: "warning",
  medium: "warning",
  // informational
  processing: "info",
  in_progress: "info",
  submitted: "info",
  low: "info",
  reprocessed: "info",
  // problems
  failed: "danger",
  rejected: "danger",
  critical: "danger",
  high: "danger",
  overdue: "danger",
  error: "danger",
  // settled
  locked: "primary",
};

export function StatusBadge({ status }) {
  return <Badge variant={STATUS_VARIANTS[status] ?? "neutral"}>{humanize(status)}</Badge>;
}
