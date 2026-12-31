import { expect, test } from "vitest";
import type { Item } from "../../shared/api/types";
import { toPaise } from "../../shared/money";
import { addLine, cartTotal, changeQty, newKey, qtyOf, removeOne } from "./cart";

const item = {
  id: "a",
  price_paise: 10000,
  options: [{ name: "Cheese", price_paise: 2500 }],
} as Item;
const plain = { item_id: "a", qty: 1, options: [], note: "" };

test("joins identical lines and keeps different ones apart", () => {
  let cart = addLine(addLine([], plain), plain);
  cart = addLine(cart, { ...plain, options: ["Cheese"] });
  expect(cart.map((c) => c.qty)).toEqual([2, 1]);
  expect(cartTotal(cart, [item])).toBe(32500);
});

test("removes a line at zero", () => {
  expect(changeQty([plain], 0, -1)).toEqual([]);
});

test("counts one dish across lines and removes the latest first", () => {
  const cart = addLine(addLine([], plain), { ...plain, options: ["Cheese"] });
  expect(qtyOf(cart, "a")).toBe(2);
  expect(removeOne(cart, "a")).toEqual([plain]);
  expect(removeOne(cart, "other")).toBe(cart);
});

test("reads prices and makes distinct order keys", () => {
  expect(toPaise("240.5")).toBe(24050);
  expect(toPaise("-3")).toBeNull();
  expect(toPaise("abc")).toBeNull();
  expect(newKey()).not.toBe(newKey());
});
