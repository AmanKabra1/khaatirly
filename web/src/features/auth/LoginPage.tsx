import { useState, type FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router";
import { call, staffStore } from "../../shared/api/client";
import type { Tokens } from "../../shared/api/types";
import { Button, ErrorText, Field } from "../../shared/ui";

export function LoginPage() {
  const navigate = useNavigate();
  const [owner, setOwner] = useState(true);
  const signIn = useMutation({
    mutationFn: (body: Record<string, FormDataEntryValue>) =>
      call<Tokens>(owner ? "/auth/owner" : "/auth/staff", { method: "POST", body }),
    onSuccess: (tokens) => {
      staffStore.write(tokens);
      void navigate({ owner: "/owner", kitchen: "/kitchen", waiter: "/waiter" }[tokens.role]);
    },
  });
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    signIn.mutate(Object.fromEntries(new FormData(event.currentTarget)));
  };

  return (
    <main className="mx-auto grid min-h-dvh max-w-sm content-center gap-4 p-6">
      <header className="awning mb-3 rounded-t-2xl px-5 py-8 text-center">
        <h1 className="text-4xl font-semibold">Khaatirly</h1>
      </header>
      <div className="flex gap-2">
        <Button quiet={!owner} onClick={() => setOwner(true)}>Owner</Button>
        <Button quiet={owner} onClick={() => setOwner(false)}>Staff</Button>
      </div>
      <form key={String(owner)} onSubmit={submit} className="grid gap-3">
        {owner ? (
          <>
            <Field label="Email" name="email" type="email" required />
            <Field label="Password" name="password" type="password" required />
          </>
        ) : (
          <>
            <Field label="Restaurant code" name="restaurant_code" autoCapitalize="none" required />
            <Field label="Login name" name="login" autoCapitalize="none" required />
            <Field label="PIN" name="pin" type="password" inputMode="numeric" required />
          </>
        )}
        <ErrorText error={signIn.error} />
        <Button disabled={signIn.isPending}>Sign in</Button>
      </form>
    </main>
  );
}
