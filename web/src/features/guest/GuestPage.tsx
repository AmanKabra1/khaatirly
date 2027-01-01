import { useState, type FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { useParams } from "react-router";
import { call } from "../../shared/api/client";
import type { GuestSession } from "../../shared/api/types";
import { Button, ErrorText, Field } from "../../shared/ui";
import { PreviewMenu } from "./PreviewMenu";
import { TableMenu } from "./TableMenu";

export function GuestPage() {
  const { qr = "" } = useParams();
  const key = `khaatirly.table.${qr}`;
  const [session, setSession] = useState<GuestSession | null>(() =>
    JSON.parse(localStorage.getItem(key) ?? "null"),
  );
  const [pin, setPin] = useState("");
  const [looking, setLooking] = useState(false);
  const join = useMutation({
    mutationFn: () =>
      call<GuestSession>("/guest/sessions", { method: "POST", body: { qr_token: qr, pin } }),
    onSuccess: (joined) => {
      localStorage.setItem(key, JSON.stringify(joined));
      setSession(joined);
    },
  });

  if (session) {
    return (
      <TableMenu
        session={session}
        onEnded={() => {
          localStorage.removeItem(key);
          setPin("");
          join.reset();
          setSession(null);
        }}
      />
    );
  }

  if (looking) return <PreviewMenu qr={qr} onOrder={() => setLooking(false)} />;

  const submit = (event: FormEvent) => {
    event.preventDefault();
    join.mutate();
  };
  return (
    <form onSubmit={submit} className="mx-auto grid min-h-dvh max-w-sm content-center gap-4 p-6">
      <header className="awning mb-3 rounded-t-2xl px-5 py-8 text-center">
        <h1 className="text-4xl font-semibold">Welcome</h1>
      </header>
      <p>Enter the table PIN printed under the QR code.</p>
      <Field label="Table PIN" type="password" autoComplete="one-time-code" inputMode="numeric" pattern="\d{4}" maxLength={4} required
        value={pin} onChange={(e) => setPin(e.target.value)} />
      <ErrorText error={join.error} />
      <Button disabled={join.isPending}>Order at this table</Button>
      <Button type="button" quiet onClick={() => setLooking(true)}>Only see the menu</Button>
    </form>
  );
}
