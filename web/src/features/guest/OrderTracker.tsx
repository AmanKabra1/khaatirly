import { Check, ChefHat, ConciergeBell, Send, Utensils } from "lucide-react";
import type { Order, OrderStatus } from "../../shared/api/types";
import { Card } from "../../shared/ui";

const STEPS = [
  { label: "Sent", Icon: Send },
  { label: "Cooking", Icon: ChefHat },
  { label: "Ready", Icon: ConciergeBell },
  { label: "Served", Icon: Utensils },
];
const AT: Record<OrderStatus, number> = { pending: 0, placed: 0, accepted: 0, cooking: 1, ready: 2, served: 3, cancelled: -1 };
const SAYS: Record<OrderStatus, string> = {
  pending: "Waiting for approval",
  placed: "Sent to the kitchen",
  accepted: "Accepted",
  cooking: "Being cooked",
  ready: "Ready",
  served: "Served",
  cancelled: "Cancelled",
};

/** Each order as a path from the guest's phone to the table. */
export function OrderTracker({ orders, wait }: { orders: Order[]; wait: number | null }) {
  return (
    <section aria-label="Your orders" className="mt-4 grid gap-2">
      <h2 className="font-semibold">Your orders</h2>
      {wait && <p className="text-sm">Usual wait: about {wait} minutes</p>}
      {orders.map((order) => {
        const at = AT[order.status];
        return (
          <Card key={order.id}>
            <div className="flex justify-between gap-3 text-sm">
              <span className="min-w-0 wrap-anywhere">{order.lines.map((l) => `${l.qty} × ${l.name}`).join(", ")}</span>
              <strong className="shrink-0 font-semibold text-orange-900">{SAYS[order.status]}</strong>
            </div>
            {order.status === "cancelled" ? (
              order.cancel_reason && <p className="text-sm text-red-700">{order.cancel_reason}</p>
            ) : (
              <ol aria-hidden className="mt-3 grid grid-cols-4">
                {STEPS.map(({ label, Icon }, i) => {
                  const done = i < at || order.status === "served";
                  const now = i === at && !done;
                  return (
                    <li key={label} className="relative grid justify-items-center gap-1 text-xs">
                      {i > 0 && <span className={`absolute top-4 right-1/2 h-0.5 w-full ${i <= at ? "bg-orange-900" : "bg-orange-900/15"}`} />}
                      <span className={`relative grid size-8 place-items-center rounded-full border-2 ${done ? "border-orange-900 bg-orange-900 text-white" : now ? "border-orange-900 bg-amber-100 motion-safe:animate-pulse" : "border-orange-900/20 bg-white text-orange-900/40"}`}>
                        {done ? <Check className="size-4" /> : <Icon className="size-4" />}
                      </span>
                      <span className={done || now ? "font-semibold" : "opacity-50"}>{label}</span>
                    </li>
                  );
                })}
              </ol>
            )}
            {order.waiter && order.status !== "served" && order.status !== "cancelled" && (
              <p className="mt-3 flex items-center gap-2 text-sm">
                <span aria-hidden className="grid size-7 place-items-center rounded-full bg-orange-900 font-bold text-white">{order.waiter[0]}</span>
                <span><strong>{order.waiter}</strong> is looking after your order</span>
              </p>
            )}
          </Card>
        );
      })}
    </section>
  );
}
