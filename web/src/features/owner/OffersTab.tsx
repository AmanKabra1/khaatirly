import type { FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import { formatPaise, toPaise } from "../../shared/money";
import type { Offer } from "../../shared/api/types";
import { Button, Card, ErrorText, Field } from "../../shared/ui";

export function OffersTab() {
  const queries = useQueryClient();
  const offers = useQuery({ queryKey: ["offers"], queryFn: () => staffCall<Offer[]>("/admin/offers") });
  const change = useMutation({
    mutationFn: ({ path, method, body }: { path: string; method: string; body?: unknown }) =>
      staffCall(path, { method, body }),
    onSettled: () => queries.invalidateQueries({ queryKey: ["offers"] }),
  });
  const add = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    const { min_order, ...rest } = data;
    const body = {
      ...rest,
      from_visit: Number(data.from_visit),
      min_order_paise: toPaise(String(min_order) || "0") ?? 0,
    };
    change.mutate(
      { path: "/admin/offers", method: "POST", body },
      { onSuccess: () => form.reset() },
    );
  };
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-[20rem_minmax(0,1fr)]">
      <Card className="self-start">
        <form onSubmit={add} className="grid gap-3">
          <h2 className="text-lg font-bold">Add an offer or gift</h2>
          <p className="text-sm">Guests see these first when they open the menu.</p>
          <Field label="Title" name="title" required maxLength={60} placeholder="Free kulfi" />
          <Field label="Details (optional)" name="details" maxLength={200} placeholder="One per table" />
          <label className="grid gap-1 text-sm font-medium">
            Type
            <select name="kind" className="min-h-11 rounded-lg border border-orange-900/30 bg-white px-3 text-base">
              <option value="offer">Offer shown in the app</option>
              <option value="gift">Gift handed over by staff</option>
            </select>
          </label>
          <Field label="Show from visit number" name="from_visit" type="number" min={1} max={100} defaultValue={2} required />
          <p className="text-xs">1 = everyone, even a first-time guest. 2 = only people who have eaten here before.</p>
          <Field label="Gift only for table orders of at least (₹)" name="min_order" inputMode="decimal" placeholder="300" />
          <p className="text-xs">A visit counts once a day, after the bill is paid. One gift per table each visit.</p>
          <Button disabled={change.isPending}>Add</Button>
        </form>
      </Card>
      <div className="grid content-start gap-2">
        <ErrorText error={offers.error ?? change.error} />
        {offers.data?.length === 0 && <p>No offers yet.</p>}
        {offers.data?.map(({ id, ...offer }) => (
          <Card key={id} className={`flex flex-wrap items-center justify-between gap-2 ${offer.active ? "" : "opacity-60"}`}>
            <span className="min-w-0 wrap-anywhere">
              <strong className="block">{offer.kind === "gift" ? "🎁" : "✨"} {offer.title}</strong>
              <span className="text-sm">
                {offer.from_visit === 1 ? "Every guest" : `From visit ${offer.from_visit}`}
                {offer.kind === "gift" && offer.min_order_paise > 0 && ` · orders from ${formatPaise(offer.min_order_paise)}`}
                {offer.details && ` · ${offer.details}`}
              </span>
            </span>
            <span className="flex gap-2">
              <Button quiet={offer.active} onClick={() => change.mutate({
                path: `/admin/offers/${id}`, method: "PUT", body: { ...offer, active: !offer.active },
              })}>{offer.active ? "Hide" : "Show"}</Button>
              <Button quiet onClick={() => window.confirm(`Delete ${offer.title}?`) &&
                change.mutate({ path: `/admin/offers/${id}`, method: "DELETE" })}>Delete</Button>
            </span>
          </Card>
        ))}
      </div>
    </div>
  );
}
