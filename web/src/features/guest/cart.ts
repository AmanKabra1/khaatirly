import type { Item } from "../../shared/api/types";

export interface CartLine { item_id: string; qty: number; options: string[]; note: string }

export function unitPrice(item: Item, options: string[]) {
  return item.options
    .filter((o) => options.includes(o.name))
    .reduce((sum, o) => sum + o.price_paise, item.price_paise);
}

const same = (a: CartLine, b: CartLine) =>
  a.item_id === b.item_id && a.note === b.note && a.options.join("|") === b.options.join("|");

export function addLine(cart: CartLine[], line: CartLine): CartLine[] {
  const found = cart.findIndex((c) => same(c, line));
  if (found < 0) return [...cart, line];
  return cart.map((c, i) => (i === found ? { ...c, qty: Math.min(c.qty + line.qty, 20) } : c));
}

export function changeQty(cart: CartLine[], index: number, by: number): CartLine[] {
  return cart
    .map((c, i) => (i === index ? { ...c, qty: Math.min(c.qty + by, 20) } : c))
    .filter((c) => c.qty > 0);
}

export const qtyOf = (cart: CartLine[], itemId: string) =>
  cart.reduce((sum, line) => sum + (line.item_id === itemId ? line.qty : 0), 0);

/** The − beside a dish takes from the line of that dish added last. */
export function removeOne(cart: CartLine[], itemId: string): CartLine[] {
  const last = cart.map((c) => c.item_id).lastIndexOf(itemId);
  return last < 0 ? cart : changeQty(cart, last, -1);
}

/** Estimate for display. The server calculates the real total. */
export function cartTotal(cart: CartLine[], items: Item[]) {
  return cart.reduce((sum, line) => {
    const item = items.find((i) => i.id === line.item_id);
    return item ? sum + unitPrice(item, line.options) * line.qty : sum;
  }, 0);
}

/** crypto.randomUUID is missing on plain http, such as a phone on local Wi-Fi. */
export const newKey = () =>
  Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
