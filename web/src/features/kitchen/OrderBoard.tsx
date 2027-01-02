import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Order, OrderStatus } from "../../shared/api/types";
import { useHandsOn } from "../../shared/useHandsOn";
import { Button, Card, ErrorText } from "../../shared/ui";

const NEXT: Partial<Record<OrderStatus, [OrderStatus, string]>> = {
  placed: ["accepted", "Accept"],
  accepted: ["cooking", "Start cooking"],
  cooking: ["ready", "Mark ready"],
  ready: ["served", "Served"],
};

const COUNTER = "khaatirly.counter";

export function useOrders() {
  return useQuery({
    queryKey: ["kitchen"],
    queryFn: () => staffCall<Order[]>("/kitchen/orders"),
    refetchInterval: 10_000,
  });
}

/** One card for each table, however many phones ordered there. */
export function OrderBoard() {
  const queries = useQueryClient();
  const orders = useOrders();
  const action = useMutation({
    mutationFn: ({ id, status, reason }: { id: string; status: OrderStatus; reason: string }) =>
      staffCall(`/orders/${id}/status`, { method: "PATCH", body: { status, reason } }),
    onSettled: () => queries.invalidateQueries(),
  });
  const finish = useMutation({
    mutationFn: ({ id, station }: { id: string; station: string }) =>
      staffCall(`/orders/${id}/ready`, { method: "POST", body: { station } }),
    onSettled: () => queries.invalidateQueries(),
  });
  const hands = useHandsOn();
  // A big kitchen gives each counter its own screen. The choice stays on this device.
  const [chosen, setChosen] = useState(() => localStorage.getItem(COUNTER) ?? "");
  const stations = [...new Set(orders.data?.flatMap((o) => o.lines.map((l) => l.station ?? "")).filter(Boolean))];
  const counter = chosen;
  const pick = (station: string) => {
    localStorage.setItem(COUNTER, station);
    setChosen(station);
  };
  const mine = (order: Order) => (counter ? order.lines.filter((l) => l.station === counter) : order.lines);
  const shown = orders.data?.filter((o) => mine(o).length) ?? [];
  const byTable = new Map<string, Order[]>();
  shown.forEach((order) => byTable.set(order.table ?? "?", [...(byTable.get(order.table ?? "?") ?? []), order]));
  const move = (id: string, status: OrderStatus, reason = "") => action.mutate({ id, status, reason });

  return (
    <section aria-label="Orders">
      <ErrorText error={orders.error ?? action.error ?? finish.error} />
      <h2 className="text-xl font-bold">Orders</h2>
      {(stations.length > 0 || counter) && (
        <div role="group" aria-label="This screen cooks" className="mt-2 flex flex-wrap items-center gap-2">
          <span className="text-sm font-semibold">This screen cooks:</span>
          {["", ...new Set([...stations, counter].filter(Boolean))].map((station) => (
            <Button key={station} quiet={station !== counter} aria-pressed={station === counter} onClick={() => pick(station)}>
              {station || "Everything"}
            </Button>
          ))}
        </div>
      )}
      {orders.data && !shown.length && <p className="mt-2">No open orders.</p>}
      <div className="mt-2 grid items-start gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {[...byTable].map(([table, tickets]) => (
          <Card key={table} className={tickets.some((o) => o.status === "placed") ? "ring-2 ring-amber-500" : ""}>
            <div className="flex justify-between gap-2 font-bold">
              <span className="text-lg">Table {table}</span>
              {tickets[0].waiter && <span className="text-sm">Waiter: {tickets[0].waiter}</span>}
            </div>
            {tickets.map((order) => {
              const next = NEXT[order.status];
              const lines = mine(order);
              const done = !!counter && order.status === "cooking" && lines.every((l) => l.ready);
              const allowed = next && (next[0] === "served" ? hands.serve : hands.work);
              return (
                <div key={order.id} className="mt-3 border-t border-orange-900/15 pt-3">
                  <p className="flex justify-between gap-2 text-xs">
                    <span>
                      {new Date(order.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                    </span>
                    {order.status === "placed"
                      ? <strong className="rounded bg-amber-200 px-2 text-sm">New</strong>
                      : <span className="text-sm font-semibold capitalize">{order.status}</span>}
                  </p>
                  <ul className="my-2">
                    {lines.map((line, i) => (
                      <li key={i}>
                        <strong>{line.qty} × {line.name}{line.ready && " ✓"}</strong>
                        <span className="block text-sm">{[...line.options, line.note].filter(Boolean).join(", ")}</span>
                      </li>
                    ))}
                  </ul>
                  {order.status === "ready" && !hands.serve && <p className="text-sm font-semibold text-green-800">Waiting for the waiter to serve</p>}
                  {done && <p className="text-sm font-semibold text-green-800">Your part is done</p>}
                  <div className="flex gap-2">
                    {allowed && !done && (
                      <Button disabled={action.isPending || finish.isPending}
                        onClick={() => counter && order.status === "cooking"
                          ? finish.mutate({ id: order.id, station: counter })
                          : move(order.id, next[0])}>
                        {counter && order.status === "cooking" ? "My dishes are ready" : next[1]}
                      </Button>
                    )}
                    {hands.work && order.status !== "ready" && (
                      <Button quiet onClick={() => {
                        const reason = window.prompt("Why is this order cancelled?");
                        if (reason?.trim()) move(order.id, "cancelled", reason);
                      }}>Cancel</Button>
                    )}
                  </div>
                </div>
              );
            })}
          </Card>
        ))}
      </div>
    </section>
  );
}
