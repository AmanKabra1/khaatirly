import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, call } from "../../shared/api/client";
import type { Diet, GuestSession, Item, Menu, Order } from "../../shared/api/types";
import { useLive } from "../../shared/live/useLive";
import { formatPaise } from "../../shared/money";
import { Button, Card, DietMark, ErrorText } from "../../shared/ui";
import { addLine, cartTotal, changeQty, newKey, type CartLine } from "./cart";
import { OrderTracker } from "./OrderTracker";
import { ServiceBell } from "./ServiceBell";
import { Welcome } from "./Welcome";

const FILTERS: [string, Diet[]][] = [
  ["All", ["veg", "jain", "egg", "nonveg"]],
  ["Veg", ["veg", "jain"]],
  ["Jain", ["jain"]],
  ["Non-veg", ["nonveg", "egg"]],
];

export function TableMenu({ session, onEnded }: { session: GuestSession; onEnded: () => void }) {
  const { token } = session;
  const queries = useQueryClient();
  const [cart, setCart] = useState<CartLine[]>([]);
  const [orderKey, setOrderKey] = useState(newKey);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState(0);
  const [wait, setWait] = useState<number | null>(null);
  useLive(token);

  const menu = useQuery({
    queryKey: ["menu", token],
    queryFn: () => call<Menu>("/guest/menu", { token }),
    refetchInterval: 30_000,
  });
  const orders = useQuery({
    queryKey: ["orders", token],
    queryFn: () => call<Order[]>("/guest/orders", { token }),
    refetchInterval: 10_000,
  });
  const ended = orders.error instanceof ApiError && orders.error.status === 401;
  useEffect(() => {
    if (ended) onEnded();
  }, [ended, onEnded]);

  // A changed cart is a new order. A retry of the same cart keeps its key.
  const update = (next: CartLine[]) => {
    setCart(next);
    setOrderKey(newKey());
    place.reset();
  };
  const place = useMutation({
    mutationFn: () =>
      call<Order & { wait_minutes: number }>("/orders", {
        method: "POST",
        token,
        body: { idempotency_key: orderKey, lines: cart },
      }),
    onSuccess: (order) => {
      setCart([]);
      setOrderKey(newKey());
      setWait(order.wait_minutes);
      // The status is at the top of the page; the button was at the bottom.
      window.scrollTo({ top: 0, behavior: "smooth" });
      void queries.invalidateQueries({ queryKey: ["orders", token] });
    },
  });

  if (!menu.data) {
    return <p className="p-6">{menu.error ? menu.error.message : "Loading the menu…"}</p>;
  }
  const { items, categories } = menu.data;
  const shown = items.filter(
    (i) => FILTERS[filter][1].includes(i.diet) && i.name.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <main className="mx-auto max-w-2xl p-4 pb-40">
      <header className="awning -mx-4 -mt-4 mb-6 flex items-center justify-between gap-4 px-5 pt-6 pb-5 sm:rounded-t-2xl">
        <h1 className="min-w-0 text-3xl leading-tight font-semibold wrap-anywhere">{session.restaurant_name}</h1>
        <p className="token grid min-h-16 min-w-16 max-w-28 shrink-0 content-center rounded-full px-2 text-center leading-tight">
          <span className="text-xs">Table</span>
          <strong className="font-display text-xl wrap-anywhere">{session.table}</strong>
        </p>
      </header>

      <Welcome token={token} items={items} ordered={!!orders.data?.some((o) => o.status !== "cancelled")}
        onAgain={(lines) => update(lines.reduce(addLine, cart))} />

      {!!orders.data?.length && <OrderTracker orders={orders.data} wait={wait} />}

      <input aria-label="Search the menu" placeholder="Search the menu" value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="mt-4 min-h-11 w-full rounded-lg border border-orange-900/30 bg-white px-3" />
      <div role="group" aria-label="Filter by diet" className="mt-2 grid grid-cols-4 rounded-lg border border-orange-900/25 bg-white p-0.5">
        {FILTERS.map(([name], i) => (
          <button key={name} type="button" aria-pressed={i === filter} onClick={() => setFilter(i)}
            className={`min-h-10 cursor-pointer rounded-md text-sm font-semibold transition-colors focus-visible:ring-2 focus-visible:ring-orange-600 focus-visible:outline-none ${i === filter ? "bg-orange-900 text-white" : "text-orange-950 hover:bg-orange-100"}`}>
            {name}
          </button>
        ))}
      </div>

      {categories.length > 1 && (
        <nav aria-label="Menu sections" className="sticky top-0 z-10 -mx-4 mt-2 flex gap-5 overflow-x-auto border-b border-orange-900/10 bg-orange-50 px-4">
          {categories.filter((c) => shown.some((i) => i.category_id === c.id)).map((c) => (
            <a key={c.id} href={`#section-${c.id}`}
              className="flex min-h-11 shrink-0 items-center text-sm font-semibold text-orange-900 focus-visible:ring-2 focus-visible:ring-orange-600 focus-visible:outline-none focus-visible:ring-inset">
              {c.name}
            </a>
          ))}
        </nav>
      )}

      {categories.map((category) => {
        const inCategory = shown.filter((i) => i.category_id === category.id);
        if (!inCategory.length) return null;
        return (
          <section key={category.id} id={`section-${category.id}`} className="mt-8 scroll-mt-16">
            <h2 className="flex items-center gap-3 text-center text-2xl font-semibold text-orange-900 before:h-px before:flex-1 before:bg-orange-400 after:h-px after:flex-1 after:bg-orange-400">{category.name}</h2>
            <div className="mt-1 divide-y divide-orange-900/10">
              {inCategory.map((item) => (
                <Dish key={item.id} item={item} onAdd={(line) => update(addLine(cart, line))} />
              ))}
            </div>
          </section>
        );
      })}

      {!!cart.length && (
        <Card className="mt-6">
          <h2 id="cart" className="scroll-mt-16 font-semibold">Your cart</h2>
          {cart.map((line, index) => (
            <div key={index} className="mt-2 flex items-center justify-between gap-2">
              <span className="text-sm">
                {items.find((i) => i.id === line.item_id)?.name ?? "Removed item"}
                <span className="block opacity-70">{[...line.options, line.note].filter(Boolean).join(", ")}</span>
              </span>
              <span className="flex shrink-0 items-center gap-2">
                <Button quiet aria-label="One less" onClick={() => update(changeQty(cart, index, -1))}>−</Button>
                {line.qty}
                <Button quiet aria-label="One more" onClick={() => update(changeQty(cart, index, 1))}>+</Button>
              </span>
            </div>
          ))}
          <ErrorText error={place.error} />
          <Button className="mt-3 w-full" disabled={place.isPending} onClick={() => place.mutate()}>
            Place order · {formatPaise(cartTotal(cart, items))}
          </Button>
          <p className="mt-1 text-center text-xs">Taxes, if any, are added on the bill.</p>
        </Card>
      )}

      <ServiceBell token={token}>
        {!!cart.length && (
          <a href="#cart" className="flex min-h-12 flex-1 items-center justify-between gap-3 rounded-xl bg-orange-900 px-4 font-semibold text-white">
            <span>View cart ({cart.reduce((n, l) => n + l.qty, 0)})</span>
            <span className="tabular-nums">{formatPaise(cartTotal(cart, items))}</span>
          </a>
        )}
      </ServiceBell>
    </main>
  );
}

function Dish({ item, onAdd }: { item: Item; onAdd: (line: CartLine) => void }) {
  const [options, setOptions] = useState<string[]>([]);
  const [note, setNote] = useState("");
  return (
    <article className="py-3">
      {/* Set like a printed menu card: the name, a dotted leader, the price. */}
      <div className="flex items-baseline gap-2">
        <DietMark diet={item.diet} />
        <h3 className="min-w-0 text-lg leading-snug font-semibold wrap-anywhere">{item.name}</h3>
        <span aria-hidden className="min-w-4 flex-1 border-b-2 border-dotted border-orange-900/25" />
        <p className="shrink-0 font-display text-lg font-semibold text-orange-900 tabular-nums">{formatPaise(item.price_paise)}</p>
      </div>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1 text-sm">
          {item.description && <p className="opacity-75">{item.description}</p>}
          {!!item.allergens.length && <p className="text-xs">Contains: {item.allergens.join(", ")}</p>}
          {!item.sold_out && (
            <details className="text-sm">
              <summary className="cursor-pointer py-2 text-orange-900">{item.options.length ? "Add-ons and note" : "Add a note"}</summary>
              {item.options.map((o) => (
                <label key={o.name} className="flex min-h-9 items-center gap-2">
                  <input type="checkbox" checked={options.includes(o.name)}
                    onChange={(e) => setOptions(e.target.checked ? [...options, o.name] : options.filter((n) => n !== o.name))} />
                  {o.name} (+{formatPaise(o.price_paise)})
                </label>
              ))}
              <input aria-label={`Note for ${item.name}`} placeholder="Less spicy, no onion…" maxLength={140}
                value={note} onChange={(e) => setNote(e.target.value)}
                className="mt-1 min-h-11 w-full rounded-lg border border-orange-900/30 px-3" />
            </details>
          )}
        </div>
        <Button quiet className="mt-1 min-w-20 shrink-0" disabled={item.sold_out}
          onClick={() => {
            const offered = item.options.map((o) => o.name).filter((n) => options.includes(n));
            onAdd({ item_id: item.id, qty: 1, options: offered, note: note.trim() });
            setOptions([]);
            setNote("");
          }}>
          {item.sold_out ? "Sold out" : "Add"}
        </Button>
      </div>
    </article>
  );
}
