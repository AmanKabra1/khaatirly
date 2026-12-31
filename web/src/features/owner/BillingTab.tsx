import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Bill, BillingSettings, Table } from "../../shared/api/types";
import { BillLines } from "../../shared/BillLines";
import { formatPaise, toPaise } from "../../shared/money";
import { Button, Card, ErrorText, Field } from "../../shared/ui";

const SELECT = "min-h-11 rounded-lg border border-orange-900/30 bg-white px-3 text-base";

export function BillingTab() {
  const queries = useQueryClient();
  const settings = useQuery({ queryKey: ["billing"], queryFn: () => staffCall<BillingSettings>("/admin/billing") });
  const save = useMutation({
    mutationFn: (body: BillingSettings) => staffCall<BillingSettings>("/admin/billing", { method: "PUT", body }),
    onSuccess: (data) => queries.setQueryData(["billing"], data),
  });
  const [problem, setProblem] = useState<Error | null>(null);
  if (!settings.data) return <p>{settings.error?.message ?? "Loading…"}</p>;
  const current = settings.data;

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    const minimum = toPaise(data.discount_min || "0");
    if (minimum === null) return setProblem(new Error("Enter the minimum as rupees, such as 1000"));
    setProblem(null);
    save.mutate({
      gst_type: data.gst_type as BillingSettings["gst_type"],
      gst_rate: Number(data.gst_rate) as 5 | 18,
      gstin: data.gstin,
      upi_id: data.upi_id.trim(),
      discount_percent: Number(data.discount_percent || 0),
      discount_min_paise: minimum,
      games_on: data.games_on === "on",
    });
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <form onSubmit={submit} className="grid gap-3">
          <h2 className="text-lg font-bold">Bill settings</h2>
          <label className="grid gap-1 text-sm font-medium">GST registration
            <select name="gst_type" defaultValue={current.gst_type} className={SELECT}>
              <option value="unregistered">Not registered (no GST)</option>
              <option value="composition">Composition (no GST on bill)</option>
              <option value="regular">Regular (GST added)</option>
            </select>
          </label>
          <label className="grid gap-1 text-sm font-medium">GST rate (regular only)
            <select name="gst_rate" defaultValue={current.gst_rate} className={SELECT}>
              <option value="5">5%</option>
              <option value="18">18% (specified premises)</option>
            </select>
          </label>
          <Field label="GSTIN" name="gstin" maxLength={15} defaultValue={current.gstin} />
          <Field label="UPI ID (such as name@bank)" name="upi_id" maxLength={80} autoCapitalize="none" defaultValue={current.upi_id} />
          <Field label="Automatic discount %" name="discount_percent" type="number" min={0} max={100} defaultValue={current.discount_percent} />
          <Field label="Only on bills from ₹" name="discount_min" inputMode="decimal" defaultValue={current.discount_min_paise / 100} />
          <label className="flex items-center gap-3 text-sm font-medium">
            <input type="checkbox" name="games_on" defaultChecked={current.games_on} className="size-5" />
            Guests can play games between tables
          </label>
          <p className="text-xs">Please confirm your GST type and rate with your accountant.</p>
          <ErrorText error={problem ?? save.error} />
          <Button disabled={save.isPending}>Save</Button>
          <p role="status" className="min-h-5 text-sm text-green-800">{save.isSuccess ? "Saved" : ""}</p>
        </form>
      </Card>
      <ManualBill />
    </div>
  );
}

/** A bill the owner makes, with their own discount. */
function ManualBill() {
  const queries = useQueryClient();
  const tables = useQuery({ queryKey: ["tables"], queryFn: () => staffCall<Table[]>("/floor/tables") });
  const make = useMutation({
    mutationFn: (body: { table_id: string; discount_percent: number }) =>
      staffCall<Bill>("/admin/bills", { method: "POST", body }),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["bills"] }),
  });
  const seated = tables.data?.filter((t) => t.pin) ?? [];
  return (
    <Card>
      <h2 className="text-lg font-bold">Make a bill yourself</h2>
      {!seated.length ? (
        <p className="text-sm">No table is occupied right now.</p>
      ) : (
        <form className="grid gap-3" onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          make.mutate({ table_id: String(data.get("table_id")), discount_percent: Number(data.get("discount") || 0) });
        }}>
          <label className="grid gap-1 text-sm font-medium">Table
            <select name="table_id" className={SELECT}>
              {seated.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
            </select>
          </label>
          <Field label="Discount %" name="discount" type="number" min={0} max={100} defaultValue={0} />
          <Button disabled={make.isPending}>Make bill</Button>
        </form>
      )}
      <ErrorText error={make.error} />
      {make.data && (
        <div className="mt-4">
          <BillLines bill={make.data} />
          <p role="status" className="mt-2 text-sm">The guest now sees this bill of {formatPaise(make.data.total_paise)}.</p>
        </div>
      )}
    </Card>
  );
}
