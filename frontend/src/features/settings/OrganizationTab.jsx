import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { FormField } from "@/components/common/FormField";
import { InlineAlert } from "@/components/common/InlineAlert";
import { ErrorState, LoadingState } from "@/components/common/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/AuthContext";
import { getTenant, updateTenant } from "@/services/organizationApi";

const schema = z.object({ name: z.string().trim().min(2, "Enter at least 2 characters").max(150, "Use 150 characters or fewer") });

function RenameForm({ tenant }) {
  const queryClient = useQueryClient();
  const { reloadUser } = useAuth();
  const [message, setMessage] = useState(null);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(schema), defaultValues: { name: tenant.name } });

  const mutation = useMutation({
    mutationFn: ({ name }) => updateTenant(name),
    onSuccess: async () => {
      setMessage({ variant: "success", text: "Organization name saved." });
      await queryClient.invalidateQueries({ queryKey: ["tenant"] });
      await reloadUser();
    },
    onError: (error) => setMessage({ variant: "error", text: error.message }),
  });

  return (
    <form onSubmit={handleSubmit((values) => mutation.mutate(values))} noValidate className="max-w-md space-y-4">
      {message ? <InlineAlert variant={message.variant}>{message.text}</InlineAlert> : null}
      <FormField label="Organization name" htmlFor="org-name" error={errors.name?.message}>
        <Input id="org-name" {...register("name")} />
      </FormField>
      <Button type="submit" disabled={mutation.isPending}>
        {mutation.isPending ? "Saving" : "Save changes"}
      </Button>
    </form>
  );
}

export function OrganizationTab() {
  const { can } = useAuth();
  const tenant = useQuery({ queryKey: ["tenant"], queryFn: getTenant });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Organization</CardTitle>
        <CardDescription>Your organization is the boundary for all data in OmniScope AI.</CardDescription>
      </CardHeader>
      <CardContent>
        {tenant.isLoading ? <LoadingState label="Loading organization" rows={2} /> : null}
        {tenant.error ? <ErrorState message={tenant.error.message} onRetry={() => tenant.refetch()} /> : null}
        {tenant.data && can("settings:manage") ? <RenameForm tenant={tenant.data} /> : null}
        {tenant.data && !can("settings:manage") ? (
          <dl className="space-y-2 text-sm">
            <div><dt className="text-muted-foreground">Name</dt><dd className="font-medium">{tenant.data.name}</dd></div>
            <p className="text-xs text-muted-foreground">Only administrators can change organization settings.</p>
          </dl>
        ) : null}
        {tenant.data ? (
          <p className="mt-4 text-xs text-muted-foreground">Identifier: {tenant.data.slug}</p>
        ) : null}
      </CardContent>
    </Card>
  );
}
