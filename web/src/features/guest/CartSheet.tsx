import { useEffect } from "react";
import type { Item } from "../../shared/api/types";
import { formatPaise } from "../../shared/money";
import { Button, ErrorText } from "../../shared/ui";
import { cartTotal, unitPrice, type CartLine } from "./cart";

interface Props {
  cart: CartLine[];
  items: Item[];
  busy: boolean;
  error: Error | null;
  onChange: (index: number, by: number) => void;
  onPlace: () => void;
  onClose: () => void;
}

/** Opens over the menu from "View cart". */
export function CartSheet({ cart, items, busy, error, onChange, onPlace, onClose }: Props) {
  useEffect(() => {
    const close = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-30 flex items-end justify-center bg-black/50" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label="Your cart" onClick={(e) => e.stopPropagation()}
        className="flex max-h-[85dvh] w-full max-w-md flex-col rounded-t-3xl bg-orange-50 p-5 shadow-2xl sm:mb-4 sm:rounded-3xl">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-2xl font-bold">Your cart</h2>
          <Button quiet autoFocus onClick={onClose}>Close</Button>
        </div>
        <ul className="mt-2 divide-y divide-orange-900/10 overflow-y-auto">
          {cart.map((line, index) => {
            const item = items.find((i) => i.id === line.item_id);
            const name = item?.name ?? "Removed item";
            return (
              <li key={index} className="flex items-center justify-between gap-3 py-3">
                <span className="min-w-0 wrap-anywhere">
                  <strong className="block">{name}</strong>
                  <span className="block text-sm opacity-70">{[...line.options, line.note].filter(Boolean).join(", ")}</span>
                  {item && <span className="text-sm tabular-nums">{formatPaise(unitPrice(item, line.options) * line.qty)}</span>}
                </span>
                <span className="flex shrink-0 items-center gap-2">
                  <Button quiet aria-label={`One less ${name}`} onClick={() => onChange(index, -1)}>−</Button>
                  <span className="min-w-6 text-center font-bold tabular-nums">{line.qty}</span>
                  <Button quiet aria-label={`One more ${name}`} onClick={() => onChange(index, 1)}>+</Button>
                </span>
              </li>
            );
          })}
        </ul>
        <p className="flex justify-between border-t-2 border-orange-900 pt-3 text-lg font-bold">
          <span>Total</span>
          <span className="tabular-nums">{formatPaise(cartTotal(cart, items))}</span>
        </p>
        <p className="text-xs">Taxes, if any, are added on the bill.</p>
        <ErrorText error={error} />
        <Button className="mt-3 w-full shrink-0" disabled={busy} onClick={onPlace}>
          Place order
        </Button>
      </div>
    </div>
  );
}
