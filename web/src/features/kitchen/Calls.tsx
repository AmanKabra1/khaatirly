import { useEffect, useRef } from "react";
import { BellRing } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { ServiceRequest } from "../../shared/api/types";
import { REQUESTS } from "../../shared/requests";
import { Button, ErrorText } from "../../shared/ui";

/** A short tone. Browsers allow it only after the person has touched the page. */
function beep() {
  try {
    const audio = new AudioContext();
    const tone = audio.createOscillator();
    tone.frequency.value = 880;
    tone.connect(audio.destination);
    tone.start();
    tone.stop(audio.currentTime + 0.25);
    tone.onended = () => void audio.close();
  } catch {
    // No sound on this device; the card is still shown.
  }
}

export function Calls({ billed = [] }: { billed?: string[] }) {
  const queries = useQueryClient();
  const calls = useQuery({
    queryKey: ["calls"],
    queryFn: () => staffCall<ServiceRequest[]>("/floor/requests"),
    refetchInterval: 10_000,
  });
  const done = useMutation({
    mutationFn: (id: string) => staffCall(`/floor/requests/${id}/done`, { method: "POST" }),
    onSettled: () => queries.invalidateQueries({ queryKey: ["calls"] }),
  });
  const seen = useRef<Set<string> | null>(null);
  useEffect(() => {
    if (!calls.data) return;
    if (seen.current && calls.data.some((c) => !seen.current!.has(c.id))) beep();
    seen.current = new Set(calls.data.map((c) => c.id));
  }, [calls.data]);

  const shown = calls.data?.filter((c) => c.kind !== "bill" || !billed.includes(c.table ?? ""));

  return (
    <div aria-live="polite">
      <ErrorText error={calls.error ?? done.error} />
      {!!shown?.length && (
        <section className="mb-6 rounded-2xl border-2 border-red-600 bg-red-50 p-3">
          <h2 className="flex items-center gap-2 text-xl font-bold"><BellRing aria-hidden className="size-5" />Tables calling ({shown.length})</h2>
          <div className="mt-2 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            {shown.map((c) => {
              const { Icon, label } = REQUESTS[c.kind];
              return (
                <div key={c.id} className="flex items-center justify-between gap-2 rounded-xl bg-white p-3 shadow-sm">
                  <span>
                    <strong className="block">Table {c.table}</strong>
                    <span className="flex items-center gap-1.5"><Icon aria-hidden className="size-4 shrink-0" />{label}</span>
                    <span className="block text-xs opacity-70">
                      {new Date(c.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                    </span>
                  </span>
                  <Button disabled={done.isPending} onClick={() => done.mutate(c.id)}>Done</Button>
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
