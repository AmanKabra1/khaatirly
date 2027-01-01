import { useQuery } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { DiaryEvent } from "../../shared/api/types";

/** Bookings and festivals in the next week, so staff and food are ready. */
export function ComingUp() {
  const events = useQuery({
    queryKey: ["coming-up"],
    queryFn: () => staffCall<DiaryEvent[]>("/floor/events"),
    refetchInterval: 60_000,
  });
  if (!events.data?.length) return null;
  return (
    <section aria-label="Coming up" className="mb-6 rounded-2xl bg-amber-100 p-4">
      <h2 className="font-bold">Coming up this week</h2>
      {events.data.map((event) => (
        <p key={event.id} className="mt-1 text-sm wrap-anywhere">
          <strong>
            {new Date(`${event.day}T00:00`).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })}
          </strong>
          {" · "}{event.title}{event.full_day && " (full day)"}
          {event.guests && ` · ${event.guests} guests`}
          {event.staff_note && ` · Staff: ${event.staff_note}`}
          {event.food_note && ` · Food: ${event.food_note}`}
        </p>
      ))}
    </section>
  );
}
