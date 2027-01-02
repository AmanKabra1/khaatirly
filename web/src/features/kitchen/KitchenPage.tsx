import { useMemo } from "react";
import { useAlerts } from "../../shared/alert";
import { staffStore } from "../../shared/api/client";
import { Approvals } from "../owner/Approvals";
import { useLive } from "../../shared/live/useLive";
import { ComingUp } from "./ComingUp";
import { Gifts } from "./Gifts";
import { OrderBoard, useOrders } from "./OrderBoard";
import { TableBoard } from "./TableBoard";

/** What the cook needs. Calls and money are on the owner's Home and the waiter's screen. */
export function KitchenPage() {
  useLive(staffStore.read()?.access_token);
  const owner = staffStore.read()?.role === "owner";
  const orders = useOrders().data;
  const news = useMemo(
    () => orders?.filter((o) => o.status === "placed").map((o) => ({ key: o.id, kind: "order" as const })),
    [orders],
  );
  useAlerts(news);
  return (
    <>
      {owner && <Approvals />}
      <ComingUp />
      <Gifts />
      <OrderBoard />
      <TableBoard />
    </>
  );
}
