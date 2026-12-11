import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { DataTable } from "@/components/common/DataTable";
import { FormField } from "@/components/common/FormField";
import { InlineAlert } from "@/components/common/InlineAlert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Drawer } from "@/components/ui/drawer";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/AuthContext";
import { Can } from "@/features/auth/Can";
import { PermissionPicker } from "@/features/settings/PermissionPicker";
import { createRole, listPermissions, listRoles, setRolePermissions } from "@/services/organizationApi";
import { humanize } from "@/utils/format";

const createSchema = z.object({
  name: z.string().regex(/^[a-z][a-z0-9_]{1,79}$/, "Use lowercase letters, digits and underscores, starting with a letter"),
  description: z.string().max(500, "Use 500 characters or fewer").optional(),
});

function CreateRoleDialog({ open, onOpenChange, catalog }) {
  const queryClient = useQueryClient();
  const [permissions, setPermissions] = useState([]);
  const [serverError, setServerError] = useState(null);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(createSchema), defaultValues: { name: "", description: "" } });

  const mutation = useMutation({
    mutationFn: (values) => createRole({ ...values, description: values.description || null, permissions }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roles"] });
      reset();
      setPermissions([]);
      setServerError(null);
      onOpenChange(false);
    },
    onError: (error) => setServerError(error.message),
  });

  return (
    <Dialog open={open} onOpenChange={(next) => { if (!next) setServerError(null); onOpenChange(next); }}>
      <DialogContent className="max-h-[90vh] max-w-xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Create custom role</DialogTitle>
          <DialogDescription>Custom roles combine individual permissions. System roles cannot be changed.</DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit((values) => mutation.mutate(values))} noValidate className="space-y-4">
          {serverError ? <InlineAlert>{serverError}</InlineAlert> : null}
          <FormField label="Role name" htmlFor="role-name" error={errors.name?.message} hint="For example data_steward">
            <Input id="role-name" {...register("name")} />
          </FormField>
          <FormField label="Description (optional)" htmlFor="role-description" error={errors.description?.message}>
            <Input id="role-description" {...register("description")} />
          </FormField>
          <PermissionPicker catalog={catalog} selected={permissions} onChange={setPermissions} />
          <DialogFooter>
            <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
            <Button type="submit" disabled={mutation.isPending}>{mutation.isPending ? "Creating" : "Create role"}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function RoleDrawer({ role, catalog, onClose }) {
  const { can } = useAuth();
  const queryClient = useQueryClient();
  const editable = !role.is_system && can("roles:manage");
  const [permissions, setPermissions] = useState(role.permissions);
  const [message, setMessage] = useState(null);

  const mutation = useMutation({
    mutationFn: () => setRolePermissions(role.id, permissions),
    onSuccess: () => {
      setMessage({ variant: "success", text: "Permissions saved." });
      queryClient.invalidateQueries({ queryKey: ["roles"] });
    },
    onError: (error) => setMessage({ variant: "error", text: error.message }),
  });

  return (
    <Drawer open onOpenChange={(open) => !open && onClose()} title={humanize(role.name)} description={role.description ?? undefined}>
      <div className="space-y-4">
        {message ? <InlineAlert variant={message.variant}>{message.text}</InlineAlert> : null}
        {role.is_system ? <p className="text-sm text-muted-foreground">System roles are read-only. Create a custom role to use a different set of permissions.</p> : null}
        <PermissionPicker catalog={catalog} selected={permissions} onChange={setPermissions} disabled={!editable} />
        {editable ? (
          <Button onClick={() => mutation.mutate()} disabled={mutation.isPending}>
            {mutation.isPending ? "Saving" : "Save permissions"}
          </Button>
        ) : null}
      </div>
    </Drawer>
  );
}

export function RolesTab() {
  const [creating, setCreating] = useState(false);
  const [selectedId, setSelectedId] = useState(null);
  const roles = useQuery({ queryKey: ["roles"], queryFn: listRoles });
  const catalog = useQuery({ queryKey: ["permissions"], queryFn: listPermissions });
  const selected = roles.data?.find((r) => r.id === selectedId);

  const columns = [
    { key: "name", header: "Role", cell: (row) => <span className="font-medium">{humanize(row.name)}</span> },
    { key: "description", header: "Description", cell: (row) => row.description ?? "" },
    { key: "type", header: "Type", cell: (row) => <Badge variant={row.is_system ? "neutral" : "info"}>{row.is_system ? "System" : "Custom"}</Badge> },
    { key: "permissions", header: "Permissions", cell: (row) => row.permissions.length },
  ];

  return (
    <div className="rounded-card border border-border bg-card shadow-card">
      <div className="flex items-center justify-between border-b border-border p-4">
        <h2 className="text-sm font-semibold">Roles and permissions</h2>
        <Can permission="roles:manage">
          <Button size="sm" onClick={() => setCreating(true)} disabled={!catalog.data}><Plus /> Create role</Button>
        </Can>
      </div>
      <DataTable
        columns={columns}
        rows={roles.data ?? []}
        rowKey={(row) => row.id}
        isLoading={roles.isLoading}
        error={roles.error}
        onRetry={() => roles.refetch()}
        onRowClick={(row) => setSelectedId(row.id)}
        emptyTitle="No roles"
      />
      {catalog.data ? <CreateRoleDialog open={creating} onOpenChange={setCreating} catalog={catalog.data} /> : null}
      {selected && catalog.data ? <RoleDrawer key={selected.id} role={selected} catalog={catalog.data} onClose={() => setSelectedId(null)} /> : null}
    </div>
  );
}
