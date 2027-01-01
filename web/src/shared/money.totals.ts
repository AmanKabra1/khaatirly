import type { Bill, BillingSettings } from "./api/types";

/** The same sums the server does, to show the owner a sample before saving. */
export function sampleBill(settings: BillingSettings, subtotal: number, name: string): Bill {
  const qualifies = subtotal >= settings.discount_min_paise;
  const percent = qualifies ? settings.discount_percent : 0;
  const discount = Math.floor((subtotal * percent + 50) / 100);
  const taxable = subtotal - discount;
  const rate = settings.gst_type === "regular" ? settings.gst_rate : 0;
  const gst = Math.floor((taxable * rate + 50) / 100);
  const extras = settings.extra_taxes.map((tax) => ({
    ...tax,
    amount_paise: Math.floor((taxable * Math.round(tax.percent * 100) + 5_000) / 10_000),
  }));
  const documents = { regular: "Tax invoice", composition: "Bill of supply", unregistered: "Bill" };
  return {
    id: "sample",
    number: "sample",
    created_at: new Date().toISOString(),
    status: "unpaid",
    method: null,
    table: "1",
    restaurant_name: name,
    document: documents[settings.gst_type],
    gstin: settings.gst_type === "unregistered" ? null : settings.gstin || null,
    lines: [{ name: "Sample dishes", qty: 1, amount_paise: subtotal }],
    subtotal_paise: subtotal,
    discount_paise: discount,
    discount_percent: percent,
    gst_rate: rate,
    cgst_paise: Math.floor(gst / 2),
    sgst_paise: gst - Math.floor(gst / 2),
    extra_taxes: extras,
    total_paise: extras.reduce((sum, tax) => sum + tax.amount_paise, taxable + gst),
    upi_link: null,
    payer: null,
  };
}
