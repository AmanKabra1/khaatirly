import { BellRing } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { ServiceRequest } from "../../shared/api/types";
import { REQUESTS } from "../../shared/requests";
import { Button, ErrorText } from "../../shared/ui";

export function Calls({ billed = [], act = true }: { billed?: string[]; act?: boolean }) {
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
                  {act && <Button disabled={done.isPending} onClick={() => done.mutate(c.id)}>Done</Button>}
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
