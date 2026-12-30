import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, call } from "../../shared/api/client";
import type { Diet, GuestSession, Item, Menu, Order, OrderStatus } from "../../shared/api/types";
import { useLive } from "../../shared/live/useLive";
import { formatPaise } from "../../shared/money";
import { Button, Card, DietMark, ErrorText } from "../../shared/ui";
import { addLine, cartTotal, changeQty, newKey, type CartLine } from "./cart";

const STATUS: Record<OrderStatus, string> = {
  placed: "Sent to the kitchen",
  accepted: "Accepted",
  cooking: "Being cooked",
  ready: "Ready",
  served: "Served",
  cancelled: "Cancelled",
};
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
    <main className="mx-auto max-w-2xl p-4 pb-24">
      <header className="rounded-2xl bg-gradient-to-br from-orange-900 to-orange-700 p-5 text-white shadow-md">
        <h1 className="text-2xl font-bold">{session.restaurant_name}</h1>
        <p className="text-sm opacity-90">Table {session.table}</p>
      </header>

      {!!orders.data?.length && (
        <Card className="mt-4">
          <h2 className="font-bold">Your orders</h2>
          {wait && <p className="text-sm">Usual wait: about {wait} minutes</p>}
          {orders.data.map((order) => (
            <div key={order.id} className="mt-2 flex justify-between gap-3 text-sm">
              <span>{order.lines.map((l) => `${l.qty} × ${l.name}`).join(", ")}</span>
              <strong className="shrink-0">{STATUS[order.status]}</strong>
            </div>
          ))}
        </Card>
      )}

      <input aria-label="Search the menu" placeholder="Search the menu" value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="mt-4 min-h-11 w-full rounded-lg border border-orange-900/30 bg-white px-3" />
      <div className="mt-2 flex flex-wrap gap-2">
        {FILTERS.map(([name], i) => (
          <Button key={name} quiet={i !== filter} onClick={() => setFilter(i)}>{name}</Button>
        ))}
      </div>

      {categories.length > 1 && (
        <nav aria-label="Menu sections" className="sticky top-0 z-10 -mx-4 mt-3 flex gap-2 overflow-x-auto bg-orange-50/95 px-4 py-2 backdrop-blur">
          {categories.filter((c) => shown.some((i) => i.category_id === c.id)).map((c) => (
            <a key={c.id} href={`#section-${c.id}`}
              className="shrink-0 rounded-full border border-orange-900/20 bg-white px-4 py-2 text-sm font-semibold">
              {c.name}
            </a>
          ))}
        </nav>
      )}

      {categories.map((category) => {
        const inCategory = shown.filter((i) => i.category_id === category.id);
        if (!inCategory.length) return null;
        return (
          <section key={category.id} id={`section-${category.id}`} className="mt-6 scroll-mt-16">
            <h2 className="text-lg font-bold">{category.name}</h2>
            <div className="mt-2 grid gap-2">
              {inCategory.map((item) => (
                <Dish key={item.id} item={item} onAdd={(line) => update(addLine(cart, line))} />
              ))}
            </div>
          </section>
        );
      })}

      {!!cart.length && (
        <Card className="mt-6">
          <h2 id="cart" className="font-bold">Your cart</h2>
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

      {!!cart.length && (
        <a href="#cart" className="fixed inset-x-4 bottom-4 mx-auto max-w-2xl rounded-lg bg-orange-900 p-3 text-center font-semibold text-white">
          View cart ({cart.reduce((n, l) => n + l.qty, 0)})
        </a>
      )}
    </main>
  );
}

function Dish({ item, onAdd }: { item: Item; onAdd: (line: CartLine) => void }) {
  const [options, setOptions] = useState<string[]>([]);
  const [note, setNote] = useState("");
  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <div>
          <DietMark diet={item.diet} />
          <h3 className="font-semibold">{item.name}</h3>
          <p className="text-sm">{formatPaise(item.price_paise)}</p>
          {item.description && <p className="text-sm opacity-70">{item.description}</p>}
          {!!item.allergens.length && <p className="text-xs">Contains: {item.allergens.join(", ")}</p>}
        </div>
        <Button disabled={item.sold_out}
          onClick={() => {
            const offered = item.options.map((o) => o.name).filter((n) => options.includes(n));
            onAdd({ item_id: item.id, qty: 1, options: offered, note: note.trim() });
            setOptions([]);
            setNote("");
          }}>
          {item.sold_out ? "Sold out" : "Add"}
        </Button>
      </div>
      {!item.sold_out && (
        <details className="mt-2 text-sm">
          <summary>{item.options.length ? "Add-ons and note" : "Add a note"}</summary>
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
    </Card>
  );
}
