import { useCallback, useRef } from "react";

const CAN_FOCUS = "button:not(:disabled), [href], input:not(:disabled), select, textarea, summary";

/** For a pop-up panel: focus moves in and stays in, Escape closes, focus goes back after. */
export function useDialog(onClose: () => void) {
  const close = useRef(onClose);
  close.current = onClose;
  return useCallback((panel: HTMLElement | null) => {
    if (!panel) return;
    const opener = document.activeElement as HTMLElement | null;
    const inside = () => [...panel.querySelectorAll<HTMLElement>(CAN_FOCUS)];
    (panel.querySelector<HTMLElement>("[data-autofocus]") ?? inside()[0])?.focus();
    const keys = (e: KeyboardEvent) => {
      if (e.key === "Escape") return close.current();
      if (e.key !== "Tab") return;
      const all = inside();
      const first = all[0];
      const last = all[all.length - 1];
      // A tapped button can be disabled or removed, leaving focus outside the panel.
      const lost = !panel.contains(document.activeElement);
      if (lost || document.activeElement === (e.shiftKey ? first : last)) {
        e.preventDefault();
        (e.shiftKey ? last : first)?.focus();
      }
    };
    window.addEventListener("keydown", keys);
    return () => {
      window.removeEventListener("keydown", keys);
      opener?.focus();
    };
  }, []);
}
