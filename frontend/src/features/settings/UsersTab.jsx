import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { DataTable } from "@/components/common/DataTable";
import { SearchInput } from "@/components/common/filters";
import { FormField } from "@/components/common/FormField";
import { InlineAlert } from "@/components/common/InlineAlert";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/AuthContext";
import { Can } from "@/features/auth/Can";
import { createUser, listRoles, listUsers, setUserRoles, updateUser } from "@/services/organizationApi";
import { humanize } from "@/utils/format";

const PAGE_SIZE = 10;

function strongPassword(value) {
  const classes = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((re) => re.test(value)).length;
  return value.length >= 12 && classes >= 3;
}

const createSchema = z.object({
  full_name: z.string().trim().min(2, "Enter at least 2 characters"),
  email: z.string().min(1, "Enter an email address").email("Enter a valid email address"),
  password: z.string().refine(strongPassword, "Use 12 or more characters with at least three of: lowercase, uppercase, digit, symbol"),
});

/** Roles that can be chosen here. Supplier accounts need a supplier record and are created with the Suppliers module. */
function assignable(roles) {
  return roles.filter((role) => role.name !== "supplier");
}

function RoleCheckboxes({ roles, selected, onChange }) {
  const toggle = (name) => onChange(selected.includes(name) ? selected.filter((n) => n !== name) : [...selected, name]);
  return (
    <fieldset className="space-y-1.5">
      <legend className="mb-1.5 text-sm font-medium">Roles</legend>
      {assignable(roles).map((role) => (
        <label key={role.id} className="flex items-start gap-2 text-sm">
          <input type="checkbox" className="mt-1" checked={selected.includes(role.name)} onChange={() => toggle(role.name)} />
          <span>
            <span className="font-medium">{humanize(role.name)}</span>
            <span className="block text-xs text-muted-foreground">{role.description}</span>
          </span>
        </label>
      ))}
    </fieldset>
  );
}

function CreateUserDialog({ open, onOpenChange, roles }) {
  const queryClient = useQueryClient();
  const [selectedRoles, setSelectedRoles] = useState([]);
  const [roleError, setRoleError] = useState(null);
  const [serverError, setServerError] = useState(null);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(createSchema), defaultValues: { full_name: "", email: "", password: "" } });

  const mutation = useMutation({
    mutationFn: (values) => createUser({ ...values, role_names: selectedRoles }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      reset();
      setSelectedRoles([]);
      setServerError(null);
      onOpenChange(false);
    },
    onError: (error) => setServerError(error.message),
  });

  const submit = (values) => {
    if (selectedRoles.length === 0) return setRoleError("Select at least one role");
    setRoleError(null);
    mutation.mutate(values);
  };

  // Show the missing-role message together with any other field errors.
  const onInvalid = () => setRoleError(selectedRoles.length === 0 ? "Select at least one role" : null);

  const changeRoles = (roles) => {
    setSelectedRoles(roles);
    if (roles.length > 0) setRoleError(null);
  };

  return (
    <Dialog open={open} onOpenChange={(next) => { if (!next) setServerError(null); onOpenChange(next); }}>
      <DialogContent className="max-h-[90vh] max-w-lg overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Add user</DialogTitle>
          <DialogDescription>Set an initial password and share it securely. Users can change it after signing in.</DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit(submit, onInvalid)} noValidate className="space-y-4">
          {serverError ? <InlineAlert>{serverError}</InlineAlert> : null}
          <FormField label="Full name" htmlFor="user-name" error={errors.full_name?.message}>
            <Input id="user-name" {...register("full_name")} />
          </FormField>
          <FormField label="Email" htmlFor="user-email" error={errors.email?.message}>
            <Input id="user-email" type="email" {...register("email")} />
          </FormField>
          <FormField label="Initial password" htmlFor="user-password" error={errors.password?.message}>
            <Input id="user-password" type="password" autoComplete="new-password" {...register("password")} />
          </FormField>
          <RoleCheckboxes roles={roles} selected={selectedRoles} onChange={changeRoles} />
          {roleError ? <p role="alert" className="text-xs text-danger">{roleError}</p> : null}
          <p className="text-xs text-muted-foreground">Supplier accounts are created from the Suppliers module, which arrives in Phase 4.</p>
          <DialogFooter>
            <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
            <Button type="submit" disabled={mutation.isPending}>{mutation.isPending ? "Adding" : "Add user"}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function EditRolesDialog({ user, roles, onClose }) {
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState(user.roles);
  const [error, setError] = useState(null);
  const mutation = useMutation({
    mutationFn: () => setUserRoles(user.id, selected),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      onClose();
    },
    onError: (err) => setError(err.message),
  });
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Roles for {user.full_name}</DialogTitle>
          <DialogDescription>{user.email}</DialogDescription>
        </DialogHeader>
        {error ? <InlineAlert className="mb-3">{error}</InlineAlert> : null}
        <RoleCheckboxes roles={roles} selected={selected} onChange={setSelected} />
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button disabled={selected.length === 0 || mutation.isPending} onClick={() => mutation.mutate()}>
            {mutation.isPending ? "Saving" : "Save roles"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function UsersTab() {
  const { user: me, can } = useAuth();
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState(null);
  const [toggling, setToggling] = useState(null);
  const [actionError, setActionError] = useState(null);
  const canManage = can("users:manage");

  const users = useQuery({ queryKey: ["users", page, search], queryFn: () => listUsers({ page, page_size: PAGE_SIZE, search }) });
  const roles = useQuery({ queryKey: ["roles"], queryFn: listRoles, enabled: canManage });

  const toggleMutation = useMutation({
    mutationFn: (target) => updateUser(target.id, { is_active: !target.is_active }),
    onSuccess: () => {
      setToggling(null);
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (error) => {
      setToggling(null);
      setActionError(error.message);
    },
  });

  const columns = [
    { key: "full_name", header: "Name", cell: (row) => <span className="font-medium">{row.full_name}</span> },
    { key: "email", header: "Email" },
    {
      key: "roles",
      header: "Roles",
      cell: (row) => (
        <div className="flex flex-wrap gap-1">
          {row.roles.map((role) => <Badge key={role} variant="primary">{humanize(role)}</Badge>)}
        </div>
      ),
    },
    { key: "status", header: "Status", cell: (row) => <StatusBadge status={row.is_active ? "active" : "inactive"} /> },
    { key: "last_login_at", header: "Last sign-in", cell: (row) => (row.last_login_at ? new Date(row.last_login_at).toLocaleString() : "Never") },
  ];
  if (canManage) {
    columns.push({
      key: "actions",
      header: "Actions",
      cell: (row) => (
        <div className="flex gap-2">
          <Button size="sm" variant="outline" disabled={!roles.data || row.supplier_id !== null} onClick={() => setEditing(row)}>
            Edit roles
          </Button>
          <Button size="sm" variant="outline" disabled={row.id === me.id} onClick={() => setToggling(row)}>
            {row.is_active ? "Deactivate" : "Activate"}
          </Button>
        </div>
      ),
    });
  }

  return (
    <div className="rounded-card border border-border bg-card shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border p-4">
        <SearchInput value={search} onChange={(v) => { setSearch(v); setPage(1); }} placeholder="Search users" label="Search users" />
        <Can permission="users:manage">
          <Button size="sm" onClick={() => setCreating(true)} disabled={!roles.data}><Plus /> Add user</Button>
        </Can>
      </div>
      {actionError ? <InlineAlert className="m-4">{actionError}</InlineAlert> : null}
      <DataTable
        columns={columns}
        rows={users.data?.items ?? []}
        rowKey={(row) => row.id}
        isLoading={users.isLoading}
        error={users.error}
        onRetry={() => users.refetch()}
        emptyTitle="No users found"
        pagination={users.data ? { page, pageSize: PAGE_SIZE, total: users.data.total, onPageChange: setPage } : undefined}
      />
      {roles.data ? <CreateUserDialog open={creating} onOpenChange={setCreating} roles={roles.data} /> : null}
      {editing && roles.data ? <EditRolesDialog user={editing} roles={roles.data} onClose={() => setEditing(null)} /> : null}
      {toggling ? (
        <ConfirmDialog
          open
          onOpenChange={(open) => !open && setToggling(null)}
          title={toggling.is_active ? "Deactivate user" : "Activate user"}
          description={
            toggling.is_active
              ? `${toggling.full_name} will no longer be able to sign in, and their current sessions stop working.`
              : `${toggling.full_name} will be able to sign in again.`
          }
          confirmLabel={toggling.is_active ? "Deactivate" : "Activate"}
          destructive={toggling.is_active}
          isLoading={toggleMutation.isPending}
          onConfirm={() => toggleMutation.mutate(toggling)}
        />
      ) : null}
    </div>
  );
}
