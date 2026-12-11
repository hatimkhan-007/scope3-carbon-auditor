import { useState } from "react";
import { PageHeader } from "@/components/common/PageHeader";
import { TabPanel, Tabs } from "@/components/common/Tabs";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/features/auth/AuthContext";
import { EntitiesTab } from "@/features/settings/EntitiesTab";
import { OrganizationTab } from "@/features/settings/OrganizationTab";
import { RolesTab } from "@/features/settings/RolesTab";
import { UsersTab } from "@/features/settings/UsersTab";

const TABS = [
  { key: "organization", label: "Organization", permission: null, Component: OrganizationTab },
  { key: "entities", label: "Entities", permission: "entities:read", Component: EntitiesTab },
  { key: "users", label: "Users", permission: "users:read", Component: UsersTab },
  { key: "roles", label: "Roles & permissions", permission: "roles:read", Component: RolesTab },
];

export function SettingsPage() {
  const { can } = useAuth();
  const visible = TABS.filter((tab) => !tab.permission || can(tab.permission));
  const [active, setActive] = useState("organization");
  const current = visible.find((tab) => tab.key === active) ?? visible[0];

  return (
    <>
      <PageHeader title="Settings" description="Manage your organization, reporting entities, users and access." />
      <Tabs tabs={visible} active={current.key} onChange={setActive} label="Settings sections" />
      <TabPanel tabKey={current.key}>
        <current.Component />
      </TabPanel>
      <Card className="mt-8">
        <CardHeader>
          <CardTitle>Not yet available</CardTitle>
          <CardDescription>These settings are planned and have no effect yet.</CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="list-disc space-y-1 pl-5 text-sm text-muted-foreground">
            <li>API configuration</li>
            <li>Reporting preferences</li>
            <li>Audit settings</li>
          </ul>
        </CardContent>
      </Card>
    </>
  );
}
