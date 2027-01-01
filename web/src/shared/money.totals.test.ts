import { expect, test } from "vitest";
import { sampleBill } from "./money.totals";

const settings = {
  gst_type: "regular" as const,
  gst_rate: 5 as const,
  gstin: "",
  upi_id: "",
  discount_percent: 10,
  discount_min_paise: 0,
  extra_taxes: [],
  games_on: true,
};

test("the sample bill adds GST after the discount", () => {
  const bill = sampleBill(settings, 100_000, "Cafe");
  expect([bill.discount_paise, bill.cgst_paise, bill.sgst_paise, bill.total_paise]).toEqual([
    10_000, 2_250, 2_250, 94_500,
  ]);
  expect(sampleBill({ ...settings, gst_type: "unregistered" }, 100_000, "Cafe").total_paise).toBe(90_000);
});
