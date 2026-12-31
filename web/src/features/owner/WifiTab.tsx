import type { FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Wifi } from "../../shared/api/types";
import { Button, Card, ErrorText, Field } from "../../shared/ui";

export function WifiTab() {
  const queries = useQueryClient();
  const wifi = useQuery({ queryKey: ["admin-wifi"], queryFn: () => staffCall<Wifi>("/admin/wifi") });
  const save = useMutation({
    mutationFn: (body: Wifi) => staffCall<Wifi>("/admin/wifi", { method: "PUT", body }),
    onSuccess: (data) => queries.setQueryData(["admin-wifi"], data),
  });
  if (!wifi.data) return <p>{wifi.error?.message ?? "Loading…"}</p>;
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    save.mutate(Object.fromEntries(new FormData(event.currentTarget)) as unknown as Wifi);
  };
  return (
    <Card className="max-w-md">
      <form onSubmit={submit} className="grid gap-3">
        <p className="text-sm">
          Guests at an open table can see this from the bell button. Use a guest network, not the one
          your billing devices use.
        </p>
        <Field label="Network name" name="wifi_name" maxLength={64} defaultValue={wifi.data.wifi_name} />
        <Field label="Password" name="wifi_password" type="password" maxLength={64} autoComplete="new-password"
          defaultValue={wifi.data.wifi_password} />
        <ErrorText error={save.error} />
        <Button disabled={save.isPending}>Save</Button>
        <p role="status" className="min-h-5 text-sm text-green-800">{save.isSuccess ? "Saved" : ""}</p>
      </form>
    </Card>
  );
}
