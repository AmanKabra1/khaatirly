import { useMemo } from "react";
import { useAlerts } from "../../shared/alert";
import { useHandsOn } from "../../shared/useHandsOn";
import { useBills, useCalls } from "../kitchen/queries";
import { useApprovals } from "./Approvals";

/** Rings on whichever owner screen is open. Calls and money only when the owner is helping. */
export function OwnerAlerts() {
  const approvals = useApprovals().data;
  const calls = useCalls().data;
  const bills = useBills().data;
  const { work } = useHandsOn();
  const news = useMemo(
    () =>
      approvals && calls && bills
        ? [
            ...approvals.map((o) => ({ key: o.id, kind: "approval" as const })),
            ...(work ? calls.filter((c) => c.kind !== "bill").map((c) => ({ key: c.id, kind: "call" as const })) : []),
            ...(work ? bills.filter((b) => b.method).map((b) => ({ key: `${b.id}:${b.method}`, kind: "money" as const })) : []),
          ]
        : undefined,
    [approvals, calls, bills, work],
  );
  useAlerts(news);
  return null;
}
