import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Profile, Tokens } from "../../shared/api/types";
import { Dialog } from "../../shared/ui.Dialog";
import { Button, Card, ErrorText, Field } from "../../shared/ui";

const initials = (name: string) => name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");

const fields = (event: FormEvent<HTMLFormElement>) => {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
};

/** The signed-in person's icon. Opens their details. */
export function ProfileButton() {
  const [open, setOpen] = useState(false);
  const name = staffStore.read()?.name ?? "";
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} aria-label={`Your profile, ${name}`}
        className="grid size-11 shrink-0 cursor-pointer place-items-center rounded-full bg-orange-400 font-bold text-orange-950 focus-visible:ring-4 focus-visible:ring-white focus-visible:outline-none">
        {initials(name) || "?"}
      </button>
      {open && <ProfilePanel onClose={() => setOpen(false)} />}
    </>
  );
}

function ProfilePanel({ onClose }: { onClose: () => void }) {
  const queries = useQueryClient();
  const me = useQuery({ queryKey: ["me"], queryFn: () => staffCall<Profile>("/auth/me") });
  const save = useMutation({
    mutationFn: (body: { name: string; phone: string; restaurant_name?: string }) =>
      staffCall<Profile>("/auth/me", { method: "PUT", body }),
    onSuccess: (data) => {
      queries.setQueryData(["me"], data);
      const tokens = staffStore.read();
      if (tokens) staffStore.write({ ...tokens, name: data.name, restaurant_name: data.restaurant_name });
    },
  });
  const secret = useMutation({
    mutationFn: (body: { current: string; new: string }) =>
      staffCall<Tokens>("/auth/me/secret", { method: "PUT", body }),
    onSuccess: (tokens) => staffStore.write(tokens),
  });
  const owner = me.data?.role === "owner";
  const word = owner ? "password" : "PIN";

  return (
    <Dialog title="Your profile" onClose={onClose}>
      <ErrorText error={me.error} />
      {me.data && (
        <>
          <Card>
            <p className="text-lg font-bold wrap-anywhere">{me.data.name}</p>
            <p className="text-sm capitalize">{me.data.role}</p>
            <p className="text-sm wrap-anywhere">{owner ? "Email" : "Login name"}: {me.data.login}</p>
            {me.data.phone && <p className="text-sm">Mobile: {me.data.phone}</p>}
            <p className="text-sm wrap-anywhere">{me.data.restaurant_name}</p>
            <p className="text-sm">Restaurant code: <strong>{me.data.restaurant_code}</strong></p>
          </Card>
          <Card>
            <h3 className="font-bold">Edit</h3>
            <form className="mt-2 grid gap-2" onSubmit={(e) => {
              const data = fields(e);
              save.mutate({ name: data.name, phone: data.phone.trim(), restaurant_name: data.restaurant_name || undefined });
            }}>
              <Field label="Your name" name="name" required maxLength={60} defaultValue={me.data.name} />
              <Field label="Mobile number" name="phone" type="tel" autoComplete="tel" maxLength={16}
                pattern="\+?[0-9][0-9 ]{5,14}" defaultValue={me.data.phone} />
              {owner && <Field label="Restaurant name" name="restaurant_name" required maxLength={80} defaultValue={me.data.restaurant_name} />}
              <ErrorText error={save.error} />
              {!owner && <p className="text-sm">The owner can see changes to your name and number.</p>}
              <Button disabled={save.isPending}>Save</Button>
              <p role="status" className="min-h-5 text-sm text-green-800">{save.isSuccess ? "Saved." : ""}</p>
            </form>
          </Card>
          <Card>
            <h3 className="font-bold">Change {word}</h3>
            <form className="mt-2 grid gap-2" onSubmit={(e) => {
              const form = e.currentTarget;
              const data = fields(e);
              secret.mutate({ current: data.current, new: data.new }, { onSuccess: () => form.reset() });
            }}>
              <Field label={`Current ${word}`} name="current" type="password" autoComplete="current-password" required />
              <Field label={owner ? "New password (10 or more)" : "New 6-digit PIN"} name="new" type="password"
                autoComplete="new-password" required minLength={owner ? 10 : 6} maxLength={owner ? 200 : 6} />
              <ErrorText error={secret.error} />
              <Button disabled={secret.isPending}>Change {word}</Button>
              <p role="status" className="text-sm text-green-800">
                {secret.isSuccess ? "Changed. Your other devices are signed out." : ""}
              </p>
            </form>
          </Card>
        </>
      )}
    </Dialog>
  );
}
