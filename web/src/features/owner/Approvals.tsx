import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Order } from "../../shared/api/types";
import { formatPaise } from "../../shared/money";
import { Button, Card, ErrorText } from "../../shared/ui";

export function useApprovals() {
  return useQuery({
    queryKey: ["approvals"],
    queryFn: () => staffCall<Order[]>("/floor/approvals"),
    refetchInterval: 5_000,
    // Only the owner approves.
    enabled: staffStore.read()?.role === "owner",
  });
}

/** Orders that wait for the owner's yes before the kitchen sees them. */
export function Approvals() {
  const queries = useQueryClient();
  const waiting = useApprovals();
  const decide = useMutation({
    mutationFn: ({ id, status, reason = "" }: { id: string; status: "placed" | "cancelled"; reason?: string }) =>
      staffCall(`/orders/${id}/status`, { method: "PATCH", body: { status, reason } }),
    onSettled: () => queries.invalidateQueries(),
  });
  if (!waiting.data?.length) return <ErrorText error={waiting.error ?? decide.error} />;
  return (
    <section aria-label="Orders to approve" className="mb-6 rounded-2xl border-2 border-amber-600 bg-amber-100 p-3">
      <h2 className="text-xl font-bold">Orders to approve ({waiting.data.length})</h2>
      <ErrorText error={decide.error} />
      <div className="mt-2 grid items-start gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {waiting.data.map((order) => (
          <Card key={order.id}>
            <p className="flex justify-between gap-2 font-bold">
              <span>Table {order.table}</span>
              <span className="tabular-nums">{formatPaise(order.total_paise)}</span>
            </p>
            <ul className="my-2">
              {order.lines.map((line, i) => (
                <li key={i} className="wrap-anywhere">
                  {line.qty} × {line.name}
                  <span className="block text-sm">{[...line.options, line.note].filter(Boolean).join(", ")}</span>
                </li>
              ))}
            </ul>
            <div className="flex gap-2">
              <Button disabled={decide.isPending} onClick={() => decide.mutate({ id: order.id, status: "placed" })}>Approve</Button>
              <Button quiet disabled={decide.isPending} onClick={() => {
                const reason = window.prompt("Why is this order rejected? The guest will see this.");
                if (reason?.trim()) decide.mutate({ id: order.id, status: "cancelled", reason });
              }}>Reject</Button>
            </div>
          </Card>
        ))}
      </div>
    </section>
  );
}
