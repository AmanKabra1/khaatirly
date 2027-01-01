import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Order, OrderStatus } from "../../shared/api/types";
import { Button, Card, ErrorText } from "../../shared/ui";

const NEXT: Partial<Record<OrderStatus, [OrderStatus, string]>> = {
  placed: ["accepted", "Accept"],
  accepted: ["cooking", "Start cooking"],
  cooking: ["ready", "Mark ready"],
  ready: ["served", "Served"],
};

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
  const byTable = new Map<string, Order[]>();
  orders.data?.forEach((order) => byTable.set(order.table ?? "?", [...(byTable.get(order.table ?? "?") ?? []), order]));
  const move = (id: string, status: OrderStatus, reason = "") => action.mutate({ id, status, reason });

  return (
    <section aria-label="Orders">
      <ErrorText error={orders.error ?? action.error} />
      <h2 className="text-xl font-bold">Orders</h2>
      {orders.data?.length === 0 && <p className="mt-2">No open orders.</p>}
      <div className="mt-2 grid items-start gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {[...byTable].map(([table, tickets]) => (
          <Card key={table} className={tickets.some((o) => o.status === "placed") ? "ring-2 ring-amber-500" : ""}>
            <div className="flex justify-between gap-2 font-bold">
              <span className="text-lg">Table {table}</span>
              {tickets[0].waiter && <span className="text-sm">Waiter: {tickets[0].waiter}</span>}
            </div>
            {tickets.map((order) => {
              const next = NEXT[order.status];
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
                    {order.lines.map((line, i) => (
                      <li key={i}>
                        <strong>{line.qty} × {line.name}</strong>
                        <span className="block text-sm">{[...line.options, line.note].filter(Boolean).join(", ")}</span>
                      </li>
                    ))}
                  </ul>
                  <div className="flex gap-2">
                    {next && <Button disabled={action.isPending} onClick={() => move(order.id, next[0])}>{next[1]}</Button>}
                    {order.status !== "ready" && (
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
