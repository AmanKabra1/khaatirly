import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { call } from "../../shared/api/client";
import type { RequestKind, ServiceRequest, Wifi } from "../../shared/api/types";
import { REQUESTS } from "../../shared/requests";
import { Button, ErrorText } from "../../shared/ui";

export function ServiceBell({ token, raised }: { token: string; raised: boolean }) {
  const queries = useQueryClient();
  const [open, setOpen] = useState(false);
  const mine = useQuery({
    queryKey: ["requests", token],
    queryFn: () => call<ServiceRequest[]>("/guest/requests", { token }),
    refetchInterval: 10_000,
  });
  const ring = useMutation({
    mutationFn: (kind: RequestKind) =>
      call<ServiceRequest>("/requests", { method: "POST", token, body: { kind } }),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["requests", token] }),
  });
  const waiting = new Set(mine.data?.map((r) => r.kind));

  return (
    <>
      <button type="button" onClick={() => setOpen(true)}
        aria-label={waiting.size ? `Service bell, ${waiting.size} waiting` : "Service bell"}
        className={`fixed right-4 z-20 grid size-16 cursor-pointer place-items-center rounded-full bg-orange-600 text-3xl shadow-xl focus-visible:ring-4 focus-visible:ring-orange-300 focus-visible:outline-none ${raised ? "bottom-20" : "bottom-4"}`}>
        <span aria-hidden>🔔</span>
        {!!waiting.size && (
          <span aria-hidden className="absolute -top-1 -right-1 grid size-6 place-items-center rounded-full bg-orange-950 text-sm font-bold text-white">
            {waiting.size}
          </span>
        )}
      </button>

      {open && (
        <div className="fixed inset-0 z-30 flex items-end justify-center bg-black/50" onClick={() => setOpen(false)}>
          <div role="dialog" aria-modal="true" aria-label="How can we help?"
            onClick={(e) => e.stopPropagation()} onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
            className="max-h-[90dvh] w-full max-w-md overflow-y-auto rounded-t-3xl bg-orange-50 p-5 shadow-2xl sm:mb-4 sm:rounded-3xl">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold">How can we help?</h2>
              <Button quiet autoFocus onClick={() => setOpen(false)}>Close</Button>
            </div>
            <div className="mt-4 grid grid-cols-3 gap-2">
              {(Object.keys(REQUESTS) as RequestKind[]).map((kind) => (
                <button key={kind} type="button" disabled={waiting.has(kind) || ring.isPending}
                  onClick={() => ring.mutate(kind)}
                  className={`grid min-h-24 cursor-pointer content-center gap-1 rounded-2xl border p-2 text-center text-sm font-semibold active:scale-95 disabled:cursor-default ${waiting.has(kind) ? "border-green-700 bg-green-50 text-green-800" : "border-orange-900/15 bg-white"}`}>
                  <span aria-hidden className="text-3xl">{waiting.has(kind) ? "✅" : REQUESTS[kind].icon}</span>
                  {waiting.has(kind) ? "On the way" : REQUESTS[kind].label}
                </button>
              ))}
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
      <p className="font-bold"><span aria-hidden>📶 </span>Free Wi-Fi</p>
      <p className="text-sm">Network: <strong>{wifi_name}</strong></p>
      {!wifi_password ? (
        <p className="text-sm">No password needed.</p>
      ) : shown ? (
        <div className="mt-2 flex items-center justify-between gap-2">
          <code className="text-lg font-bold break-all select-all">{wifi_password}</code>
          {/* Copying needs https; on a local address the text can still be selected. */}
          {navigator.clipboard && (
            <Button quiet onClick={() => void navigator.clipboard.writeText(wifi_password).then(() => setCopied(true))}>
              {copied ? "Copied" : "Copy"}
            </Button>
          )}
        </div>
      ) : (
        <Button className="mt-2 w-full" onClick={() => setShown(true)}>Show password</Button>
      )}
    </div>
  );
}
