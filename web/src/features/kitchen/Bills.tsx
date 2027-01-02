import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Bill, PayMethod, Table } from "../../shared/api/types";
import { formatPaise } from "../../shared/money";
import { Button, Card, ErrorText } from "../../shared/ui";

/** Bills waiting for money, on the owner's Home. */
export function Bills({ act = true }: { act?: boolean }) {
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
  const tables = useQuery({ queryKey: ["tables"], queryFn: () => staffCall<Table[]>("/floor/tables") });
  const discount = useMutation({
    mutationFn: (body: { table_id: string; discount_percent: number }) =>
      staffCall("/admin/bills", { method: "POST", body }),
    onSettled: () => queries.invalidateQueries(),
  });
  if (!bills.data?.length) return <ErrorText error={bills.error} />;
  return (
    <section aria-label="Bills to collect" className="mb-6 rounded-2xl border-2 border-green-700 bg-green-50 p-3">
      <h2 className="text-xl font-bold">Bills to collect ({bills.data.length})</h2>
      <ErrorText error={paid.error ?? discount.error} />
      <div className="mt-2 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {bills.data.map((bill) => (
          <Card key={bill.id}>
            <p className="flex justify-between gap-2 font-bold">
              <span className="min-w-0 wrap-anywhere">Table {bill.table}{bill.payer && ` · ${bill.payer}`}</span>
              <span className="tabular-nums">{formatPaise(bill.total_paise)}</span>
            </p>
            <p className="text-sm">
              {bill.method ? `Guest chose ${bill.method === "upi" ? "UPI" : bill.method}` : "Not chosen yet"}
            </p>
            <form className="mt-2 flex items-end gap-2" onSubmit={(e) => {
              e.preventDefault();
              const table = tables.data?.find((t) => t.label === bill.table);
              const value = Number(new FormData(e.currentTarget).get("discount"));
              if (table) discount.mutate({ table_id: table.id, discount_percent: value });
            }}>
              <label className="grid flex-1 gap-1 text-xs font-semibold">Discount % for this bill only
                <input name="discount" type="number" min={0} max={100} required key={bill.id}
                  defaultValue={bill.discount_percent}
                  className="min-h-11 w-full rounded-lg border border-orange-900/30 bg-white px-3 text-base" />
              </label>
              <Button quiet disabled={discount.isPending}>Apply</Button>
            </form>
            {!act && <p className="mt-2 text-sm">The waiter collects this.</p>}
            {act && <p className="mt-2 text-sm font-semibold">Money received by:</p>}
            <div className="mt-1 grid grid-cols-3 gap-2" hidden={!act}>
              {(["cash", "upi", "card"] as const).map((method) => (
                <Button key={method} quiet={bill.method !== method} disabled={paid.isPending}
                  onClick={() => window.confirm(`Table ${bill.table}${bill.payer ? ` (${bill.payer})` : ""} paid ${formatPaise(bill.total_paise)}?`) &&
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
