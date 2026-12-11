import { EmptyState, ErrorState, LoadingState } from "@/components/common/states";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

/** Container that gives every chart the same loading, error and empty handling. */
export function ChartCard({
  title,
  description,
  isLoading,
  error,
  onRetry,
  isEmpty,
  emptyMessage,
  children,
}) {
  let body = children;
  if (isLoading) body = <LoadingState label={`Loading ${title}`} rows={4} />;
  else if (error) body = <ErrorState message={error.message} onRetry={onRetry} />;
  else if (isEmpty) body = <EmptyState title="No data to display" description={emptyMessage} />;

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description ? <CardDescription>{description}</CardDescription> : null}
      </CardHeader>
      <CardContent className="min-h-48">{body}</CardContent>
    </Card>
  );
}
