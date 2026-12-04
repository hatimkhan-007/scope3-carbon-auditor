import { Construction } from "lucide-react";
import { EmptyState } from "@/components/common/states";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { NAV_BY_KEY } from "@/routes/navigation";

/** Honest placeholder for modules that are scheduled but not implemented yet. */
export function ModulePage({ navKey }) {
  const item = NAV_BY_KEY[navKey];
  if (!item) return null;

  return (
    <>
      <PageHeader title={item.label} description={item.description} />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <EmptyState
            icon={<Construction className="size-8" />}
            title="This module is not implemented yet"
            description={`It is scheduled for Phase ${item.phase} of the build. No data is shown because none is available from the backend.`}
          />
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Planned capabilities</CardTitle>
            <CardDescription>Scope of this module when it is delivered.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1.5 pl-5 text-sm">
              {item.planned.map((entry) => (
                <li key={entry}>{entry}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
