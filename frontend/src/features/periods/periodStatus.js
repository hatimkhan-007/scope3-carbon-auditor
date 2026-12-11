/** Lifecycle presentation helpers. The backend owns the rules; this only labels them. */
export const LIFECYCLE = ["draft", "data_collection", "calculated", "pending_review", "approved", "locked"];

export function transitionAction(from, to) {
  if (to === "data_collection" && from === "draft") {
    return { label: "Start data collection", description: "The period will open for data uploads and calculations." };
  }
  if (to === "data_collection" && from === "calculated") {
    return { label: "Reopen for data", description: "The period returns to data collection so more data can be loaded." };
  }
  if (to === "data_collection" && from === "pending_review") {
    return {
      label: "Reject and return",
      description: "The period returns to data collection and its approval status is set to rejected.",
      destructive: true,
    };
  }
  if (to === "pending_review") {
    return { label: "Submit for review", description: "The period will be sent to a reviewer for approval." };
  }
  if (to === "approved") {
    return { label: "Approve period", description: "Approving confirms the calculated inventory for this period." };
  }
  if (to === "locked") {
    return {
      label: "Lock period",
      description: "Locking freezes this period. Later corrections must be made as versioned restatements. This cannot be undone.",
      destructive: true,
    };
  }
  return { label: `Move to ${to}`, description: "" };
}
