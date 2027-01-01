import { useQuery } from "@tanstack/react-query";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Bill, GiftDue, ServiceRequest } from "../../shared/api/types";
import { useLive } from "../../shared/live/useLive";
import { Bills } from "../kitchen/Bills";
import { Calls } from "../kitchen/Calls";
import { ComingUp } from "../kitchen/ComingUp";
import { Gifts } from "../kitchen/Gifts";
import { OrderBoard, useOrders } from "../kitchen/OrderBoard";
import { TableBoard } from "../kitchen/TableBoard";

/** What is waiting for someone to act. Shares its data with the panels below. */
export function useNeeds() {
  const calls = useQuery({
    queryKey: ["calls"],
    queryFn: () => staffCall<ServiceRequest[]>("/floor/requests"),
    refetchInterval: 10_000,
  });
  const bills = useQuery({ queryKey: ["bills"], queryFn: () => staffCall<Bill[]>("/floor/bills"), refetchInterval: 5_000 });
  const gifts = useQuery({ queryKey: ["gifts"], queryFn: () => staffCall<GiftDue[]>("/floor/gifts"), refetchInterval: 10_000 });
  const orders = useOrders();
  const billed = bills.data?.map((b) => b.table) ?? [];
  const chips = [
    ["Calling", calls.data?.filter((c) => c.kind !== "bill" || !billed.includes(c.table ?? "")).length ?? 0, "bg-red-700"],
    ["Bills to collect", billed.length, "bg-green-800"],
    ["New orders", orders.data?.filter((o) => o.status === "placed").length ?? 0, "bg-amber-700"],
    ["Food ready", orders.data?.filter((o) => o.status === "ready").length ?? 0, "bg-orange-900"],
    ["Gifts to give", gifts.data?.length ?? 0, "bg-amber-700"],
  ] as const;
  return { billed, chips, total: chips.reduce((sum, [, count]) => sum + count, 0) };
}

export function HomeTab() {
  useLive(staffStore.read()?.access_token);
  const { billed, chips, total } = useNeeds();
  return (
    <>
      <p role="status" className="mb-4 flex flex-wrap gap-2">
        {total === 0 && <span className="font-semibold">All clear. Nothing is waiting for you.</span>}
        {chips.filter(([, count]) => count > 0).map(([label, count, colour]) => (
          <span key={label} className={`rounded-full px-3 py-1 text-sm font-semibold text-white ${colour}`}>
            {label}: {count}
          </span>
        ))}
      </p>
      <Calls billed={billed} />
      <Bills />
      <Gifts />
      <OrderBoard />
      <TableBoard />
      <div className="mt-8"><ComingUp /></div>
    </>
  );
}
