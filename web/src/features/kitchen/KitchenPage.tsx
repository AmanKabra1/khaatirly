import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Order, OrderStatus, Table } from "../../shared/api/types";
import { useLive } from "../../shared/live/useLive";
import { Button, Card, ErrorText } from "../../shared/ui";
import { Bills } from "./Bills";
import { Calls } from "./Calls";
import { Gifts } from "./Gifts";

const NEXT: Partial<Record<OrderStatus, [OrderStatus, string]>> = {
  placed: ["accepted", "Accept"],
  accepted: ["cooking", "Start cooking"],
  cooking: ["ready", "Mark ready"],
  ready: ["served", "Served"],
};

export function KitchenPage() {
  const queries = useQueryClient();
  useLive(staffStore.read()?.access_token);
  const orders = useQuery({
    queryKey: ["kitchen"],
    queryFn: () => staffCall<Order[]>("/kitchen/orders"),
    refetchInterval: 10_000,
  });
  const tables = useQuery({
    queryKey: ["tables"],
    queryFn: () => staffCall<Table[]>("/floor/tables"),
    refetchInterval: 30_000,
  });
  const action = useMutation({
    mutationFn: ({ path, method = "POST", body }: { path: string; method?: string; body?: unknown }) =>
      staffCall(path, { method, body }),
    onSettled: () => queries.invalidateQueries(),
  });
  const move = (id: string, status: OrderStatus, reason = "") =>
    action.mutate({ path: `/orders/${id}/status`, method: "PATCH", body: { status, reason } });

  return (
    <>
      <ErrorText error={orders.error ?? action.error} />
      <Calls />
      <Bills />
      <Gifts />
      <h2 className="text-xl font-bold">Orders</h2>
      {orders.data?.length === 0 && <p className="mt-2">No open orders.</p>}
      <div className="mt-2 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {orders.data?.map((order) => {
          const next = NEXT[order.status];
          return (
            <Card key={order.id}>
              <div className="flex justify-between font-bold">
                <span>Table {order.table}</span>
                <span className="capitalize">{order.status}</span>
              </div>
              <p className="text-xs">
                {new Date(order.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
              </p>
              {order.waiter && <p className="text-xs font-semibold">Waiter: {order.waiter}</p>}
              <ul className="my-3">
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
            </Card>
          );
        })}
      </div>

      <h2 className="mt-8 text-xl font-bold">Tables</h2>
      <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-6">
        {tables.data?.map((table) => (
          <Card key={table.id}>
            <p className="font-bold">{table.label}</p>
            <p className="min-h-8 text-sm">
              {table.pin ? <>PIN <strong className="text-2xl">{table.pin}</strong></> : "Free"}
            </p>
            <Button quiet={!!table.pin} className="mt-2 w-full"
              onClick={() => action.mutate({ path: `/floor/tables/${table.id}/${table.pin ? "close" : "open"}` })}>
              {table.pin ? "Close" : "Open"}
            </Button>
          </Card>
        ))}
      </div>
    </>
  );
}
