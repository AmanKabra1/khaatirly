import type { Bill } from "./api/types";
import { formatPaise } from "./money";

function Row({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <p className={`flex justify-between gap-3 ${strong ? "mt-1 border-t-2 border-orange-900 pt-1 text-lg font-bold" : "text-sm"}`}>
      <span className="min-w-0 wrap-anywhere">{label}</span>
      <span className="shrink-0 tabular-nums">{value}</span>
    </p>
  );
}

export function BillLines({ bill }: { bill: Bill }) {
  return (
    <section aria-label={`${bill.document} ${bill.number}`}>
      <h2 className="font-bold">{bill.restaurant_name}</h2>
      <p className="text-xs">
        {bill.document} {bill.number} · Table {bill.table}{bill.payer && ` · ${bill.payer}`} · {new Date(bill.created_at).toLocaleDateString("en-IN")}
        {bill.gstin && ` · GSTIN ${bill.gstin}`}
      </p>
      <div className="mt-2">
        {bill.lines.map((line, i) => (
          <Row key={i} label={`${line.qty} × ${line.name}`} value={formatPaise(line.amount_paise)} />
        ))}
      </div>
      <div className="mt-2 border-t border-orange-900/20 pt-1">
        <Row label="Subtotal" value={formatPaise(bill.subtotal_paise)} />
        {bill.discount_paise > 0 && <Row label={`Discount ${bill.discount_percent}%`} value={`− ${formatPaise(bill.discount_paise)}`} />}
        {bill.gst_rate > 0 && (
          <>
            <Row label={`CGST ${bill.gst_rate / 2}%`} value={formatPaise(bill.cgst_paise)} />
            <Row label={`SGST ${bill.gst_rate / 2}%`} value={formatPaise(bill.sgst_paise)} />
          </>
        )}
        {bill.extra_taxes?.map((tax) => (
          <Row key={tax.name} label={`${tax.name} ${tax.percent}%`} value={formatPaise(tax.amount_paise)} />
        ))}
        <Row label="Total" value={formatPaise(bill.total_paise)} strong />
      </div>
    </section>
  );
}
