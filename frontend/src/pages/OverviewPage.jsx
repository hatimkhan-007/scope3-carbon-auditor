import { CircleCheckBig } from "lucide-react";
import { Link } from "react-router-dom";
import { PageHeader } from "@/components/common/PageHeader";
import { SystemStatus } from "@/components/common/SystemStatus";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { NAV_ITEMS } from "@/routes/navigation";

export function OverviewPage() {
  return (
    <>
      <PageHeader
        title="Overview"
        description="The executive dashboard is built in Phase 4, after the data and calculation APIs exist. Until then this page shows live platform status and delivery progress."
      />
      <div className="grid gap-6 xl:grid-cols-2">
        <SystemStatus />
        <Card>
          <CardHeader>
            <CardTitle>Module delivery plan</CardTitle>
            <CardDescription>The phase in which each module is built.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="divide-y divide-border">
              {NAV_ITEMS.filter((item) => item.key !== "overview").map((item) => (
                <li key={item.key} className="flex items-center justify-between py-2 text-sm">
                  <Link to={item.path} className="font-medium hover:text-primary">
                    {item.label}
                  </Link>
                  <Badge variant="neutral">Phase {item.phase}</Badge>
                </li>
              ))}
            </ul>
            <p className="mt-4 flex items-center gap-2 text-xs text-muted-foreground">
              <CircleCheckBig className="size-4 text-success" aria-hidden="true" />
              Foundation complete: design system, layout, routing, API client, database schema.
            </p>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
