import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BellRing, ChefHat, ConciergeBell, Users } from "lucide-react";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Board, ServiceSettings, Table, Task } from "../../shared/api/types";
import { useLive } from "../../shared/live/useLive";
import { waited } from "../../shared/time";
import { byArea } from "../../shared/areas";
import { Button, Card, ErrorText } from "../../shared/ui";

const STATES = {
  call: { label: "Calling", Icon: BellRing, look: "border-red-600 bg-red-100" },
  ready: { label: "Food ready", Icon: ConciergeBell, look: "border-green-700 bg-green-100" },
  cooking: { label: "Ordered", Icon: ChefHat, look: "border-orange-600 bg-orange-100" },
  seated: { label: "Seated", Icon: Users, look: "border-amber-500 bg-amber-50" },
  free: { label: "Free", Icon: null, look: "border-dashed border-orange-900/25 bg-white/60" },
} as const;

function stateOf(table: Table, tasks: Task[]): keyof typeof STATES {
  if (tasks.some((t) => t.kind === "request")) return "call";
  if (tasks.some((t) => t.status === "ready")) return "ready";
  if (tasks.length) return "cooking";
  return table.pin ? "seated" : "free";
}

/** The room at a glance: what each table needs and who is on it. */
export function FloorTab() {
  const queries = useQueryClient();
  useLive(staffStore.read()?.access_token);
  const board = useQuery({ queryKey: ["board"], queryFn: () => staffCall<Board>("/floor/board"), refetchInterval: 5_000 });
  const tables = useQuery({ queryKey: ["tables"], queryFn: () => staffCall<Table[]>("/floor/tables"), refetchInterval: 10_000 });
  const settings = useQuery({ queryKey: ["service"], queryFn: () => staffCall<ServiceSettings>("/admin/service") });
  const change = useMutation({
    mutationFn: ({ path, method = "POST", body }: { path: string; method?: string; body?: unknown }) =>
      staffCall(path, { method, body }),
    onSettled: () => queries.invalidateQueries(),
  });

  if (!board.data || !settings.data) {
    return <p>{(board.error ?? settings.error)?.message ?? "Loading…"}</p>;
  }
  const { waiters, tasks, orders_per_waiter: limit } = board.data;
  const onDuty = waiters.filter((w) => w.on_duty);
  const unassigned = tasks.filter((t) => !t.waiter_id).length;
  const save = (part: Partial<ServiceSettings>) =>
    change.mutate({ path: "/admin/service", method: "PUT", body: { ...settings.data, ...part } });
  const name = (id: string | null) => waiters.find((w) => w.id === id)?.name;

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div className="grid content-start gap-6">
        <ErrorText error={change.error ?? tables.error} />
        <section aria-label="Tables">
          <h2 className="text-lg font-bold">Live floor</h2>
          {byArea(tables.data ?? []).map(([area, rows]) => (
          <div key={area}>
          {area && <h3 className="mt-3 font-semibold">{area}</h3>}
          <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-4">
            {rows.map((table) => {
              const mine = tasks.filter((t) => t.table === table.label);
              const { label, Icon, look } = STATES[stateOf(table, mine)];
              const names = [...new Set(mine.map((t) => name(t.waiter_id)).filter(Boolean))];
              return (
                <div key={table.id} className={`grid min-h-28 content-between gap-2 rounded-2xl border-2 p-3 ${look}`}>
                  <p className="text-2xl font-bold">{table.label}</p>
                  <p className="flex items-center gap-1.5 text-sm font-semibold">
                    {Icon && <Icon aria-hidden className="size-4 shrink-0" />}{label}
                  </p>
                  <p className="text-xs wrap-anywhere">{names.join(", ")}</p>
                </div>
              );
            })}
          </div>
          </div>
          ))}
        </section>

        <section aria-label="Work in progress">
          <h2 className="text-lg font-bold">Work in progress ({tasks.length})</h2>
          {unassigned > 0 && (
            <p role="status" className="mt-1 rounded-lg bg-amber-100 p-2 text-sm font-semibold">
              {unassigned} waiting for a waiter. {onDuty.length
                ? "Everyone is full. Pick a waiter below or raise the limit."
                : "No waiter is on duty."}
            </p>
          )}
          <div className="mt-2 grid gap-2">
            {tasks.map((task) => (
              <Card key={task.id} className="flex flex-wrap items-center justify-between gap-2">
                <span className="min-w-0 wrap-anywhere">
                  <strong>Table {task.table}</strong> · {task.title}
                  <span className="block text-xs opacity-70">{waited(task.created_at)}</span>
                </span>
                <select aria-label={`Waiter for table ${task.table}, ${task.title}`} value={task.waiter_id ?? ""}
                  onChange={(e) => change.mutate({ path: "/floor/assign", body: { kind: task.kind, id: task.id, waiter_id: e.target.value || null } })}
                  className="min-h-11 rounded-lg border border-orange-900/30 bg-white px-3">
                  <option value="">Next free waiter</option>
                  {onDuty.map((w) => <option key={w.id} value={w.id}>{w.name} ({w.load})</option>)}
                </select>
              </Card>
            ))}
          </div>
        </section>
      </div>

      <div className="grid content-start gap-3">
        <Card>
          <h2 className="font-bold">Waiters</h2>
          {!waiters.length && <p className="text-sm">Add waiters under Staff.</p>}
          {waiters.map((w) => (
            <div key={w.id} className="mt-3">
              <p className="flex justify-between gap-2 text-sm">
                <strong className="min-w-0 wrap-anywhere">{w.name}</strong>
                <span>{w.on_duty ? `${w.load} of ${limit}` : "Off duty"}</span>
              </p>
              <div aria-hidden className="mt-1 h-2 overflow-hidden rounded-full bg-orange-900/10">
                <div className={`h-full rounded-full ${w.load >= limit ? "bg-red-600" : "bg-green-700"}`}
                  style={{ width: `${Math.min(w.load / limit, 1) * 100}%` }} />
              </div>
            </div>
          ))}
        </Card>
        <Card>
          <h2 className="font-bold">Orders per waiter</h2>
          <p className="text-sm">How many a waiter gets at once. Raise it when the room is busy and staff are few.</p>
          <div className="mt-2 flex items-center justify-between gap-2">
            <Button quiet aria-label="Fewer orders per waiter" disabled={limit <= 1 || change.isPending}
              onClick={() => save({ orders_per_waiter: limit - 1 })}>−</Button>
            <output className="text-3xl font-bold">{limit}</output>
            <Button quiet aria-label="More orders per waiter" disabled={limit >= 20 || change.isPending}
              onClick={() => save({ orders_per_waiter: limit + 1 })}>+</Button>
          </div>
        </Card>
        <Card>
          <label className="flex cursor-pointer items-start gap-3">
            <input type="checkbox" className="mt-1 size-5" checked={settings.data.approve_orders}
              disabled={change.isPending} onChange={(e) => save({ approve_orders: e.target.checked })} />
            <span>
              <strong className="block">I approve each order</strong>
              <span className="text-sm">The kitchen sees an order only after you approve it. Turn off when you are away.</span>
            </span>
          </label>
        </Card>
        <Card>
          <label className="flex cursor-pointer items-start gap-3">
            <input type="checkbox" className="mt-1 size-5" checked={settings.data.self_start}
              disabled={change.isPending} onChange={(e) => save({ self_start: e.target.checked })} />
            <span>
              <strong className="block">Guests start by themselves</strong>
              <span className="text-sm">The PIN is printed on each table card. Turn off if strangers send orders, and staff will give a new PIN each time.</span>
            </span>
          </label>
        </Card>
      </div>
    </div>
  );
}
