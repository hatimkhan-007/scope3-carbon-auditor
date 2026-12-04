import { Link } from "react-router-dom";
import { EmptyState } from "@/components/common/states";
import { Button } from "@/components/ui/button";

export function NotFoundPage() {
  return (
    <EmptyState
      title="Page not found"
      description="The page you requested does not exist."
      action={
        <Button asChild>
          <Link to="/overview">Go to overview</Link>
        </Button>
      }
    />
  );
}
