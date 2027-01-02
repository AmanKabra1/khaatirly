import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Bill, BillingSettings, ExtraTax, Table } from "../../shared/api/types";
import { BillLines } from "../../shared/BillLines";
import { formatPaise, toPaise } from "../../shared/money";
import { sampleBill } from "../../shared/money.totals";
import { Button, Card, ErrorText, Field } from "../../shared/ui";

const SELECT = "min-h-11 w-full min-w-0 rounded-lg border border-orange-900/30 bg-white px-3 text-base";

export function BillingTab() {
  const queries = useQueryClient();
  const settings = useQuery({ queryKey: ["billing"], queryFn: () => staffCall<BillingSettings>("/admin/billing") });
  const save = useMutation({
    mutationFn: (body: BillingSettings) => staffCall<BillingSettings>("/admin/billing", { method: "PUT", body }),
    onSuccess: (data) => queries.setQueryData(["billing"], data),
  });
  const [problem, setProblem] = useState<Error | null>(null);
  // What is typed now, before saving, so the sample bill follows the form.
  const [draft, setDraft] = useState<Partial<BillingSettings>>({});
  const [rows, setRows] = useState<ExtraTax[] | null>(null);
  if (!settings.data) return <p>{settings.error?.message ?? "Loading…"}</p>;
  const current = settings.data;
  const taxes = rows ?? current.extra_taxes;
  const shown = { ...current, ...draft, extra_taxes: taxes.filter((t) => t.name.trim() && t.percent > 0) };
  const setTax = (at: number, part: Partial<ExtraTax>) =>
    setRows(taxes.map((tax, i) => (i === at ? { ...tax, ...part } : tax)));

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    const minimum = toPaise(data.discount_min || "0");
    if (minimum === null) return setProblem(new Error("Enter the minimum as rupees, such as 1000"));
    setProblem(null);
    save.mutate({
      gst_type: data.gst_type as BillingSettings["gst_type"],
      gst_rate: Number(data.gst_rate ?? current.gst_rate) as 5 | 18,
      gstin: data.gstin ?? current.gstin,
      upi_id: data.upi_id.trim(),
      discount_percent: Number(data.discount_percent || 0),
      discount_min_paise: minimum,
      games_on: data.games_on === "on",
      extra_taxes: taxes.filter((t) => t.name.trim() && t.percent > 0),
    });
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <form onSubmit={submit} className="grid gap-3" onChange={(e) => {
          const data = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
          setDraft({
            gst_type: data.gst_type as BillingSettings["gst_type"],
            gst_rate: Number(data.gst_rate ?? current.gst_rate) as 5 | 18,
            gstin: data.gstin ?? current.gstin,
            discount_percent: Math.min(100, Math.max(0, Number(data.discount_percent || 0))),
            discount_min_paise: toPaise(data.discount_min || "0") ?? 0,
          });
        }}>
          <h2 className="text-lg font-bold">Bill settings</h2>
          {!current.upi_id && (
            <p role="status" className="rounded-lg bg-amber-100 p-3 text-sm font-medium">
              Guests cannot pay by UPI yet. Add your UPI ID below and save, then the QR appears on their bill.
            </p>
          )}
          <label className="grid gap-1 text-sm font-medium">GST registration
            <select name="gst_type" defaultValue={current.gst_type} className={SELECT}>
              <option value="unregistered">Not registered (no GST)</option>
              <option value="composition">Composition (no GST on bill)</option>
              <option value="regular">Regular (GST added)</option>
            </select>
          </label>
          {shown.gst_type === "regular" && (
            <label className="grid gap-1 text-sm font-medium">GST rate
              <select name="gst_rate" defaultValue={shown.gst_rate} className={SELECT}>
                <option value="5">5% (CGST 2.5% + SGST 2.5%)</option>
                <option value="18">18% (CGST 9% + SGST 9%, specified premises)</option>
              </select>
            </label>
          )}
          {shown.gst_type !== "unregistered" && (
            <>
              <Field label="GSTIN" name="gstin" maxLength={15} defaultValue={shown.gstin} />
              {!shown.gstin && <p className="text-xs text-red-800">A GST bill needs your GSTIN printed on it.</p>}
            </>
          )}
          <Field label="UPI ID (such as name@bank)" name="upi_id" maxLength={80} autoCapitalize="none" defaultValue={current.upi_id} />
          <Field label="Automatic discount %" name="discount_percent" type="number" min={0} max={100} defaultValue={current.discount_percent} />
          <Field label="Only on bills from ₹" name="discount_min" inputMode="decimal" defaultValue={current.discount_min_paise / 100} />
          <fieldset className="grid gap-2">
            <legend className="text-sm font-semibold">Your own taxes and charges</legend>
            {taxes.map((tax, i) => (
              <div key={i} className="flex items-end gap-2">
                <label className="grid min-w-0 flex-1 gap-1 text-xs font-medium">Name
                  <input value={tax.name} maxLength={30} placeholder="Packing"
                    onChange={(e) => setTax(i, { name: e.target.value })}
                    className="min-h-11 w-full rounded-lg border border-orange-900/30 bg-white px-3 text-base" />
                </label>
                <label className="grid w-20 gap-1 text-xs font-medium">%
                  <input type="number" min={0} max={30} step="0.01" value={tax.percent || ""}
                    onChange={(e) => setTax(i, { percent: Number(e.target.value) })}
                    className="min-h-11 w-full rounded-lg border border-orange-900/30 bg-white px-3 text-base" />
                </label>
                <Button type="button" quiet onClick={() => setRows(taxes.filter((_, j) => j !== i))}>Remove</Button>
              </div>
            ))}
            {taxes.length < 5 && (
              <Button type="button" quiet onClick={() => setRows([...taxes, { name: "", percent: 0 }])}>Add a tax or charge</Button>
            )}
            <p className="text-xs">Added on the food total after discount. A service charge must not be added by itself; guests in India choose whether to pay it.</p>
          </fieldset>
          <label className="flex items-center gap-3 text-sm font-medium">
            <input type="checkbox" name="games_on" defaultChecked={current.games_on} className="size-5" />
            Guests can play games between tables
          </label>
          <p className="text-xs">Please confirm your GST type and rate with your accountant.</p>
          <ErrorText error={problem ?? save.error} />
          <div className="rounded-lg border border-dashed border-orange-900/40 p-3">
            <p className="mb-2 text-sm font-semibold">A ₹1,000 order will look like this</p>
            <BillLines bill={sampleBill(shown, 100_000, staffStore.read()?.restaurant_name ?? "")} />
          </div>
          <Button disabled={save.isPending}>Save</Button>
          <p role="status" className="min-h-5 text-sm text-green-800">
            {save.isSuccess ? "Saved. Unpaid bills now use these settings." : ""}
          </p>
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
  const recent = useQuery({ queryKey: ["bills", "recent"], queryFn: () => staffCall<Bill[]>("/admin/bills") });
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
      {!!recent.data?.length && (
        <section aria-label="Last bills" className="mt-4">
          <h3 className="font-semibold">Last bills</h3>
          <p className="text-xs">A discount you give stays on that one visit. The next guests get only the automatic one.</p>
          <ul className="mt-1 divide-y divide-orange-900/10">
            {recent.data.map((bill) => (
              <li key={bill.id} className="flex justify-between gap-2 py-2 text-sm">
                <span className="min-w-0 wrap-anywhere">
                  <strong>Table {bill.table}</strong> · {bill.number}
                  <span className="block text-xs">
                    {bill.discount_percent ? `Discount ${bill.discount_percent}%` : "No discount"} · {bill.status === "paid" ? "Paid" : "Waiting"}
                  </span>
                </span>
                <span className="tabular-nums">{formatPaise(bill.total_paise)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      {make.data && (
        <div className="mt-4">
          <BillLines bill={make.data} />
          <p role="status" className="mt-2 text-sm">The guest now sees this bill of {formatPaise(make.data.total_paise)}.</p>
        </div>
      )}
    </Card>
  );
}
