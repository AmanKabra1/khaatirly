import { useEffect, useRef, type ReactNode } from "react";
import { Button } from "./ui";

/** A pop-up over the page. The browser keeps the keyboard inside and closes it on Esc. */
export function Dialog({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (!box.current?.open) box.current?.showModal();
  }, []);
  return (
    <dialog ref={box} aria-label={title} onClose={onClose}
      onClick={(e) => e.target === box.current && onClose()}
      className="m-auto max-h-[90dvh] w-[min(32rem,94vw)] overflow-y-auto rounded-2xl bg-orange-50 p-0 text-orange-950 shadow-xl backdrop:bg-black/50">
      <div className="sticky top-0 flex items-center justify-between gap-3 border-b border-orange-900/15 bg-orange-50 px-4 py-3">
        <h2 className="text-lg font-bold">{title}</h2>
        <Button quiet onClick={onClose}>Close</Button>
      </div>
      <div className="grid gap-4 p-4">{children}</div>
    </dialog>
  );
}
