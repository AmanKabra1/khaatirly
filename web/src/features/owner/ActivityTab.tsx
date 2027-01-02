import { useQuery } from "@tanstack/react-query";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Activity } from "../../shared/api/types";
import { useLive } from "../../shared/live/useLive";
import { Card, ErrorText } from "../../shared/ui";

const time = (at: string) => new Date(at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

/** The owner's window on the room and the kitchen. Nothing here needs a tap. */
export function ActivityTab() {
  useLive(staffStore.read()?.access_token);
  const activity = useQuery({
    queryKey: ["activity"],
    queryFn: () => staffCall<Activity>("/admin/activity"),
    refetchInterval: 5_000,
  });
  if (!activity.data) return <p>{activity.error?.message ?? "Loading…"}</p>;
  const { staff, happenings } = activity.data;
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <section aria-label="Staff now" className="grid content-start gap-3">
        <h2 className="text-lg font-bold">Staff now</h2>
        {!staff.length && <p>Add waiters and kitchen staff under Staff.</p>}
        {staff.map((person) => (
          <Card key={`${person.role}-${person.name}`}>
            <p className="flex justify-between gap-2">
              <strong className="min-w-0 wrap-anywhere">{person.name} · <span className="capitalize">{person.role}</span></strong>
              <span className="shrink-0 text-sm">{person.on_duty === false ? "Off duty" : `${person.done_today} done today`}</span>
            </p>
            {person.now.length
              ? person.now.map((line, i) => <p key={i} className="text-sm wrap-anywhere">{line}</p>)
              : <p className="text-sm">Free right now</p>}
          </Card>
        ))}
      </section>
      <section aria-label="Today" className="content-start">
        <h2 className="text-lg font-bold">Today, newest first</h2>
        {!happenings.length && <p className="mt-2">Nothing has happened yet today.</p>}
        <ol className="mt-2 grid gap-2">
          {happenings.map((h, i) => (
            <li key={i} className="flex gap-3 rounded-xl bg-white p-3 text-sm shadow-sm">
              <span className="shrink-0 tabular-nums">{time(h.at)}</span>
              <span className="min-w-0 wrap-anywhere">
                <strong>Table {h.table}</strong> · {h.what}{h.by && ` · by ${h.by}`}
              </span>
            </li>
          ))}
        </ol>
      </section>
      <ErrorText error={activity.error} />
    </div>
  );
}
