import { ErrorState, LoadingState } from "@/components/common/states";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useSystemStatus } from "@/hooks/useSystemStatus";

export function SystemStatus() {
  const { data, error, isLoading, refetch } = useSystemStatus();

  let body;
  if (isLoading) {
    body = <LoadingState label="Checking system status" rows={3} />;
  } else if (error) {
    body = (
      <ErrorState
        title="Backend unreachable"
        message={error.message}
        onRetry={() => void refetch()}
      />
    );
  } else if (data) {
    body = (
      <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm">
        <dt className="text-muted-foreground">API</dt>
        <dd>
          <StatusBadge status={data.status} />
        </dd>
        <dt className="text-muted-foreground">Database ({data.database.engine})</dt>
        <dd>
          <StatusBadge status={data.database.connected ? "connected" : "error"} />
        </dd>
        <dt className="text-muted-foreground">Version</dt>
        <dd>{data.version}</dd>
        <dt className="text-muted-foreground">Environment</dt>
        <dd>{data.environment}</dd>
      </dl>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>System status</CardTitle>
        <CardDescription>Live response from the backend API.</CardDescription>
      </CardHeader>
      <CardContent>{body}</CardContent>
    </Card>
  );
}
