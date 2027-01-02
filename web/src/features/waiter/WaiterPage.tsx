import { useEffect, useMemo } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BellRing, ConciergeBell, Coffee, Hourglass } from "lucide-react";
import { staffCall, staffStore } from "../../shared/api/client";
import type { MyWork, Task } from "../../shared/api/types";
import { useAlerts } from "../../shared/alert";
import { useLive } from "../../shared/live/useLive";
import { waited } from "../../shared/time";
import { Button, ErrorText } from "../../shared/ui";
import { Gifts } from "../kitchen/Gifts";

/** Calls and food ready to carry come first; the rest is still cooking. */
const urgency = (t: Task) => (t.kind === "request" ? 0 : t.status === "ready" ? 1 : 2);

export function WaiterPage() {
  const queries = useQueryClient();
  useLive(staffStore.read()?.access_token);
  const work = useQuery({
    queryKey: ["work"],
    queryFn: () => staffCall<MyWork>("/waiter/work"),
    refetchInterval: 5_000,
  });
  const change = useMutation({
    mutationFn: ({ path, method = "POST", body }: { path: string; method?: string; body?: unknown }) =>
      staffCall(path, { method, body }),
    onSettled: () => queries.invalidateQueries({ queryKey: ["work"] }),
  });

  // Food to carry, a call and money each sound different. A new way to pay rings again.
  const news = useMemo(
    () =>
      work.data?.tasks
        .filter((t) => urgency(t) < 2)
        .map((t) => ({
          key: `${t.id}:${t.status}:${t.method}`,
          kind: t.bill_id ? ("money" as const) : t.kind === "request" ? ("call" as const) : ("ready" as const),
        })),
    [work.data],
  );
  useAlerts(news);

  // Keeps the screen awake on duty, because a locked phone cannot ring.
  const onDuty = work.data?.on_duty;
  useEffect(() => {
    if (!onDuty || !("wakeLock" in navigator)) return;
    let lock: WakeLockSentinel | undefined;
    const take = () => void navigator.wakeLock.request("screen").then((l) => (lock = l)).catch(() => {});
    take();
    document.addEventListener("visibilitychange", take);
    return () => {
      document.removeEventListener("visibilitychange", take);
      void lock?.release();
    };
  }, [onDuty]);

  if (!work.data) return <p>{work.error?.message ?? "Loading…"}</p>;
  const { on_duty, tasks } = work.data;
  const sorted = [...tasks].sort((a, b) => urgency(a) - urgency(b));

  return (
    <div className="mx-auto grid max-w-md gap-3">
      <button type="button" role="switch" aria-checked={on_duty} disabled={change.isPending}
        onClick={() => change.mutate({ path: "/waiter/duty", method: "PUT", body: { on_duty: !on_duty } })}
        className={`flex min-h-20 cursor-pointer items-center justify-between gap-3 rounded-2xl px-5 text-left text-white shadow focus-visible:ring-4 focus-visible:ring-orange-300 focus-visible:outline-none ${on_duty ? "bg-green-800" : "bg-stone-600"}`}>
        <span>
          <strong className="block text-xl">{on_duty ? "On duty" : "Off duty"}</strong>
          <span className="text-sm">{on_duty ? "New work comes to you" : "Tap to start receiving work"}</span>
        </span>
        <span aria-hidden className={`flex h-8 w-14 shrink-0 rounded-full bg-white/30 p-1 ${on_duty ? "justify-end" : ""}`}>
          <span className="size-6 rounded-full bg-white" />
        </span>
      </button>
      <p className="text-sm">Keep this screen open, or turn on phone notifications above.</p>
      <ErrorText error={change.error} />
      <Gifts base="/waiter" />

      {!sorted.length && (
        <p className="grid justify-items-center gap-2 py-12 text-center">
          <Coffee aria-hidden className="size-10 text-orange-900/50" />
          {on_duty ? "Nothing for you right now." : "You will get no work while off duty."}
        </p>
      )}

      {sorted.map((task) => {
        const call = task.kind === "request";
        const ready = task.status === "ready";
        const Icon = call ? BellRing : ready ? ConciergeBell : Hourglass;
        return (
          <article key={task.id}
            className={`rounded-2xl border-2 bg-white p-4 shadow-sm ${call ? "border-red-600" : ready ? "border-green-700" : "border-orange-900/10"}`}>
            <div className="flex items-start justify-between gap-3">
              <p className="text-3xl font-bold">{task.table}</p>
              <p className="text-sm">{waited(task.created_at)}</p>
            </div>
            <p className={`flex items-center gap-2 font-semibold ${call ? "text-red-700" : ready ? "text-green-800" : ""}`}>
              <Icon aria-hidden className="size-5 shrink-0" />
              {call ? "Table is calling" : ready ? "Pick up from the kitchen" : "Kitchen is cooking"}
            </p>
            <p className="wrap-anywhere">{task.title}</p>
            {task.bill_id ? (
              <div className="mt-3 grid grid-cols-3 gap-2">
                <p className="col-span-3 text-sm font-semibold">Money received by:</p>
                {(["cash", "upi", "card"] as const).map((method) => (
                  <Button key={method} quiet={task.method !== method} disabled={change.isPending}
                    onClick={() => change.mutate({ path: `/waiter/bills/${task.bill_id}/paid`, body: { method } })}>
                    {method === "upi" ? "UPI" : method === "cash" ? "Cash" : "Card"}
                  </Button>
                ))}
              </div>
            ) : (call || ready) && (
              <Button className="mt-3 w-full" disabled={change.isPending}
                onClick={() => change.mutate({ path: `/waiter/tasks/${task.kind}/${task.id}/done` })}>
                {call ? "Done" : "Served"}
              </Button>
            )}
          </article>
        );
      })}
    </div>
  );
}
