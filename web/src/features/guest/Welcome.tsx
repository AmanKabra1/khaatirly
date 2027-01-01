import { useState } from "react";
import { Gift, Lock, Sparkles } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { call } from "../../shared/api/client";
import type { GuestOffer, Item, Welcome as Info } from "../../shared/api/types";
import { formatPaise } from "../../shared/money";
import { InstallCard } from "../../shared/pwa/InstallCard";
import { Button, ErrorText } from "../../shared/ui";
import type { CartLine } from "./cart";
import { VISITOR_KEY, visitorKey } from "./visitor";
import { useDialog } from "../../shared/ui/useDialog";

interface Props {
  token: string;
  items: Item[];
  onAgain: (lines: CartLine[]) => void;
}

/** Shown first when the menu opens: the owner's offers and gifts, and last time's dishes. */
export function Welcome({ token, items, onAgain }: Props) {
  const queries = useQueryClient();
  const [open, setOpen] = useState(true);
  const [forgotten, setForgotten] = useState(false);
  const panel = useDialog(() => setOpen(false));
  const info = useQuery({
    queryKey: ["welcome", token],
    queryFn: () => call<Info>("/guest/welcome", { method: "POST", token, body: { visitor: visitorKey() } }),
    enabled: !forgotten,
    refetchInterval: 20_000,
  });
  const claim = useMutation({
    mutationFn: (id: string) =>
      call<Info>(`/guest/gifts/${id}`, { method: "POST", token, body: { visitor: visitorKey() } }),
    onSuccess: (data) => queries.setQueryData(["welcome", token], data),
  });
  const forget = useMutation({
    mutationFn: () => call("/guest/forget", { method: "POST", token, body: { visitor: visitorKey() } }),
    onSuccess: () => {
      localStorage.removeItem(VISITOR_KEY);
      setForgotten(true);
      setOpen(false);
    },
  });

  if (!info.data || forgotten) return null;
  const { visit, last_order, offers } = info.data;
  if (visit === 1 && !offers.length) return null;
  const again = last_order.filter((d) => items.some((i) => i.id === d.item_id && !i.sold_out));
  const ready = offers.filter((o) => !o.visits_left && o.gift !== "given" && !o.blocked).length;

  return (
    <>
      {/* Only for people who come back, never on a first visit. */}
      {visit > 1 && <InstallCard why="You are a regular here. Keep Khaatirly handy for next time." />}
      <button type="button" onClick={() => setOpen(true)}
        className="mt-3 flex min-h-12 w-full cursor-pointer items-center justify-between gap-3 rounded-xl border border-amber-600/40 bg-gradient-to-r from-amber-100 to-orange-100 px-4 text-left font-semibold focus-visible:ring-2 focus-visible:ring-orange-600 focus-visible:outline-none">
        <span className="flex items-center gap-2"><Gift aria-hidden className="size-5 text-orange-900" />{visit > 1 ? "Welcome back" : "Offers for you"}</span>
        <span className="shrink-0 text-sm text-orange-900">{ready ? `${ready} for you` : "See"}</span>
      </button>

      {open && (
        <div className="fixed inset-0 z-30 flex items-end justify-center bg-black/50" onClick={() => setOpen(false)}>
          <div ref={panel} role="dialog" aria-modal="true" aria-label={visit > 1 ? "Welcome back" : "Welcome"}
            onClick={(e) => e.stopPropagation()}
            className="max-h-[90dvh] w-full max-w-md overflow-y-auto rounded-t-3xl bg-orange-50 p-5 shadow-2xl sm:mb-4 sm:rounded-3xl">
            <h2 className="text-2xl font-bold">{visit > 1 ? "Welcome back!" : "Welcome!"}</h2>
            {visit > 1 && <p className="text-sm">This is visit number {visit}. Good to see you again.</p>}

            {offers.map((offer) => (
              <OfferCard key={offer.id} offer={offer} busy={claim.isPending}
                onClaim={() => claim.mutate(offer.id)} />
            ))}
            <ErrorText error={claim.error ?? forget.error} />

            {!!last_order.length && (
              <section className="mt-3 rounded-2xl border border-orange-900/10 bg-white p-4">
                <h3 className="font-semibold">Last time you had</h3>
                <p className="text-sm wrap-anywhere">{last_order.map((d) => `${d.qty} × ${d.name}`).join(", ")}</p>
                {!!again.length && (
                  <Button quiet className="mt-2 w-full" onClick={() => {
                    onAgain(again.map((d) => ({ item_id: d.item_id, qty: Math.min(d.qty, 20), options: [], note: "" })));
                    setOpen(false);
                  }}>Add the same to cart</Button>
                )}
              </section>
            )}

            <Button data-autofocus className="mt-4 w-full" onClick={() => setOpen(false)}>See the menu</Button>
            <p className="mt-2 text-center text-xs">
              We remember this phone to count visits. No name or number is kept.{" "}
              <button type="button" disabled={forget.isPending} onClick={() => forget.mutate()}
                className="min-h-9 cursor-pointer font-semibold underline">Forget me</button>
            </p>
          </div>
        </div>
      )}
    </>
  );
}

function OfferCard({ offer, busy, onClaim }:
  { offer: GuestOffer; busy: boolean; onClaim: () => void }) {
  const locked = offer.visits_left > 0;
  const Icon = locked ? Lock : offer.kind === "gift" ? Gift : Sparkles;
  return (
    <section className={`mt-3 rounded-2xl border p-4 ${locked ? "border-dashed border-orange-900/30 bg-white/60" : "border-amber-600/40 bg-white"}`}>
      <h3 className="font-semibold wrap-anywhere">
        <Icon aria-hidden className="mr-2 inline size-4 text-orange-900" />{offer.title}
      </h3>
      {offer.details && <p className="text-sm wrap-anywhere">{offer.details}</p>}
      {locked ? (
        <p className="text-sm font-semibold text-orange-900">
          Visit {offer.visits_left === 1 ? "once more" : `${offer.visits_left} more times`} to get this
        </p>
      ) : offer.gift === "given" ? (
        <p className="text-sm font-semibold text-green-800">You have received this gift</p>
      ) : offer.gift === "waiting" ? (
        <p className="text-sm font-semibold text-green-800">The staff will bring it to your table</p>
      ) : offer.kind === "gift" ? (
        offer.blocked ? (
          <p className="text-sm font-semibold text-orange-900">
            {offer.blocked === "order_first" && "Order from this phone first, then tap here again for your gift"}
            {offer.blocked === "table_taken" && "This table already has a gift for this visit"}
            {offer.blocked === "min_order" && `For table orders of ${formatPaise(offer.min_order_paise)} or more`}
          </p>
        ) : <Button className="mt-2 w-full" disabled={busy} onClick={onClaim}>Get my gift</Button>
      ) : (
        <p className="text-sm text-orange-900">Tell the staff when you pay</p>
      )}
    </section>
  );
}
