import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Table } from "../../shared/api/types";
import { byArea } from "../../shared/areas";
import { Button, Card, ErrorText } from "../../shared/ui";

export function TableBoard() {
  const queries = useQueryClient();
  const tables = useQuery({
    queryKey: ["tables"],
    queryFn: () => staffCall<Table[]>("/floor/tables"),
    refetchInterval: 15_000,
  });
  const action = useMutation({
    mutationFn: (path: string) => staffCall(path, { method: "POST" }),
    onSettled: () => queries.invalidateQueries(),
  });
  return (
    <section aria-label="Tables" className="mt-8">
      <h2 className="text-xl font-bold">Tables</h2>
      <ErrorText error={tables.error ?? action.error} />
      {byArea(tables.data ?? []).map(([area, rows]) => (
        <div key={area}>
          {area && <h3 className="mt-3 font-semibold">{area}</h3>}
          <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-6">
            {rows.map((table) => (
              <Card key={table.id}>
                <p className="font-bold">{table.label}</p>
                <p className="min-h-8 text-sm">
                  {table.pin ? <>PIN <strong className="text-2xl">{table.pin}</strong></> : "Free"}
                </p>
                <Button quiet={!!table.pin} className="mt-2 w-full" disabled={action.isPending}
                  onClick={() => action.mutate(`/floor/tables/${table.id}/${table.pin ? "close" : "open"}`)}>
                  {table.pin ? "Close" : "Open"}
                </Button>
              </Card>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}
