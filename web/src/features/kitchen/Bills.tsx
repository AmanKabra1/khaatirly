import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Bill, PayMethod } from "../../shared/api/types";
import { formatPaise } from "../../shared/money";
import { Button, Card, ErrorText } from "../../shared/ui";

/** Bills waiting for money, for the counter. */
export function Bills() {
  const queries = useQueryClient();
  const bills = useQuery({
    queryKey: ["bills"],
    queryFn: () => staffCall<Bill[]>("/floor/bills"),
    refetchInterval: 5_000,
  });
  const paid = useMutation({
    mutationFn: ({ id, method }: { id: string; method: PayMethod }) =>
      staffCall(`/floor/bills/${id}/paid`, { method: "POST", body: { method } }),
    onSettled: () => queries.invalidateQueries(),
  });
  if (!bills.data?.length) return <ErrorText error={bills.error} />;
  return (
    <section aria-label="Bills to collect" className="mb-6">
      <h2 className="text-xl font-bold">Bills to collect</h2>
      <ErrorText error={paid.error} />
      <div className="mt-2 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {bills.data.map((bill) => (
          <Card key={bill.id}>
            <p className="flex justify-between gap-2 font-bold">
              <span>Table {bill.table}</span>
              <span className="tabular-nums">{formatPaise(bill.total_paise)}</span>
            </p>
            <p className="text-sm">
              {bill.method ? `Guest chose ${bill.method === "upi" ? "UPI" : bill.method}` : "Not chosen yet"}
            </p>
            <p className="mt-2 text-sm font-semibold">Money received by:</p>
            <div className="mt-1 grid grid-cols-3 gap-2">
              {(["cash", "upi", "card"] as const).map((method) => (
                <Button key={method} quiet={bill.method !== method} disabled={paid.isPending}
                  onClick={() => window.confirm(`Table ${bill.table} paid ${formatPaise(bill.total_paise)}?`) &&
                    paid.mutate({ id: bill.id, method })}>
                  {method === "upi" ? "UPI" : method === "cash" ? "Cash" : "Card"}
                </Button>
              ))}
            </div>
          </Card>
        ))}
      </div>
    </section>
  );
}
