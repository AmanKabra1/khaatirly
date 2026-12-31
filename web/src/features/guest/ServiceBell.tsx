import { useEffect, useState, type ReactNode } from "react";
import { Bell, Check, Wifi as WifiIcon } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { call } from "../../shared/api/client";
import type { RequestKind, ServiceRequest, Wifi } from "../../shared/api/types";
import { REQUESTS } from "../../shared/requests";
import { Button, ErrorText, Eye } from "../../shared/ui";

/** The bar along the bottom: the cart link, when there is one, and the bell beside it. */
export function ServiceBell({ token, children }: { token: string; children?: ReactNode }) {
  const queries = useQueryClient();
  const [open, setOpen] = useState(false);
  const mine = useQuery({
    queryKey: ["requests", token],
    queryFn: () => call<ServiceRequest[]>("/guest/requests", { token }),
    refetchInterval: 5_000,
  });
  const ring = useMutation({
    mutationFn: (kind: RequestKind) =>
      call<ServiceRequest>("/requests", { method: "POST", token, body: { kind } }),
    onSuccess: () => {
      void queries.invalidateQueries({ queryKey: ["bill", token] });
      return queries.invalidateQueries({ queryKey: ["requests", token] });
    },
  });
  const waiting = new Set(mine.data?.map((r) => r.kind));

  // On the window: a tapped button is disabled or removed, so focus leaves the panel.
  useEffect(() => {
    if (!open) return;
    const close = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);

  return (
    <>
      <div className="fixed inset-x-0 bottom-0 z-20 border-t border-orange-900/10 bg-orange-50 px-4 py-3">
        <div className="mx-auto flex max-w-2xl gap-3">
          {children}
          <button type="button" onClick={() => setOpen(true)}
            aria-label={waiting.size ? `Call staff, ${waiting.size} waiting` : "Call staff"}
            className={`relative flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-xl border border-orange-900/25 bg-white font-semibold focus-visible:ring-2 focus-visible:ring-orange-600 focus-visible:outline-none ${children ? "w-14 shrink-0" : "flex-1"}`}>
            <Bell aria-hidden className="size-5" />
            {!children && "Call staff"}
            {!!waiting.size && (
              <span aria-hidden className="absolute -top-2 -right-1 grid size-6 place-items-center rounded-full bg-orange-950 text-sm font-bold text-white">
                {waiting.size}
              </span>
            )}
          </button>
        </div>
      </div>

      {open && (
        <div className="fixed inset-0 z-30 flex items-end justify-center bg-black/50" onClick={() => setOpen(false)}>
          <div role="dialog" aria-modal="true" aria-label="How can we help?"
            onClick={(e) => e.stopPropagation()}
            className="max-h-[90dvh] w-full max-w-md overflow-y-auto rounded-t-3xl bg-orange-50 p-5 shadow-2xl sm:mb-4 sm:rounded-3xl">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold">How can we help?</h2>
              <Button quiet autoFocus onClick={() => setOpen(false)}>Close</Button>
            </div>
            <div className="mt-4 grid grid-cols-3 gap-2">
              {(Object.keys(REQUESTS) as RequestKind[]).map((kind) => {
                const sent = waiting.has(kind);
                const Icon = sent ? Check : REQUESTS[kind].Icon;
                return (
                  <button key={kind} type="button" disabled={sent || ring.isPending}
                    onClick={() => ring.mutate(kind)}
                    className={`grid min-h-24 cursor-pointer content-center justify-items-center gap-2 rounded-2xl border p-2 text-center text-sm font-semibold active:scale-95 disabled:cursor-default ${sent ? "border-green-700 bg-green-50 text-green-800" : "border-orange-900/15 bg-white"}`}>
                    <Icon aria-hidden className="size-7" strokeWidth={1.5} />
                    {sent ? "On the way" : REQUESTS[kind].label}
                  </button>
                );
              })}
            </div>
            <p role="status" className="mt-2 min-h-5 text-sm">
              {waiting.size ? "The staff have been told." : ""}
            </p>
            <ErrorText error={ring.error} />
            <WifiCard token={token} />
          </div>
        </div>
      )}
    </>
  );
}

function WifiCard({ token }: { token: string }) {
  const [shown, setShown] = useState(false);
  const [copied, setCopied] = useState(false);
  const wifi = useQuery({ queryKey: ["wifi", token], queryFn: () => call<Wifi>("/guest/wifi", { token }) });
  if (!wifi.data?.wifi_name) return null;
  const { wifi_name, wifi_password } = wifi.data;
  return (
    <div className="mt-3 rounded-2xl border border-orange-900/15 bg-white p-4">
      <p className="flex items-center gap-2 font-bold"><WifiIcon aria-hidden className="size-4" />Free Wi-Fi</p>
      <p className="text-sm">Network: <strong>{wifi_name}</strong></p>
      {!wifi_password ? (
        <p className="text-sm">No password needed.</p>
      ) : shown ? (
        <div className="mt-2 flex items-center justify-between gap-2">
          <code className="min-w-0 text-lg font-bold break-all select-all">{wifi_password}</code>
          <Button quiet aria-label="Hide password" onClick={() => setShown(false)}><Eye open /></Button>
          {/* Copying needs https; on a local address the text can still be selected. */}
          {navigator.clipboard && (
            <Button quiet onClick={() => void navigator.clipboard.writeText(wifi_password).then(() => setCopied(true))}>
              {copied ? "Copied" : "Copy"}
            </Button>
          )}
        </div>
      ) : (
        <Button className="mt-2 flex w-full items-center justify-center gap-2" onClick={() => setShown(true)}>
          <Eye open={false} />Show password
        </Button>
      )}
    </div>
  );
}
