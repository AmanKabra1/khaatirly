import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { GiftDue } from "../../shared/api/types";
import { Button, ErrorText } from "../../shared/ui";

export function Gifts({ base = "/floor", act = true }: { base?: "/floor" | "/waiter"; act?: boolean }) {
  const queries = useQueryClient();
  const due = useQuery({
    queryKey: ["gifts"],
    queryFn: () => staffCall<GiftDue[]>(`${base}/gifts`),
    refetchInterval: 10_000,
  });
  const given = useMutation({
    mutationFn: (id: string) => staffCall(`${base}/gifts/${id}/given`, { method: "POST" }),
    onSettled: () => queries.invalidateQueries({ queryKey: ["gifts"] }),
  });
  return (
    <div aria-live="polite">
      <ErrorText error={due.error ?? given.error} />
      {!!due.data?.length && (
        <section className="mb-6 rounded-2xl border-2 border-amber-500 bg-amber-50 p-3">
          <h2 className="text-xl font-bold">🎁 Gifts to give ({due.data.length})</h2>
          <div className="mt-2 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            {due.data.map((gift) => (
              <div key={gift.id} className="flex items-center justify-between gap-2 rounded-xl bg-white p-3 shadow-sm">
                <span className="min-w-0 wrap-anywhere">
                  <strong className="block">Table {gift.table}</strong>
                  {gift.title}
                </span>
                {act && <Button disabled={given.isPending} onClick={() => given.mutate(gift.id)}>Given</Button>}
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
