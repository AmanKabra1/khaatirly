import { staffStore } from "../../shared/api/client";
import { useLive } from "../../shared/live/useLive";
import { ComingUp } from "./ComingUp";
import { Gifts } from "./Gifts";
import { OrderBoard } from "./OrderBoard";
import { TableBoard } from "./TableBoard";

/** What the cook needs. Calls and money are on the owner's Home and the waiter's screen. */
export function KitchenPage() {
  useLive(staffStore.read()?.access_token);
  return (
    <>
      <ComingUp />
      <Gifts />
      <OrderBoard />
      <TableBoard />
    </>
  );
}
