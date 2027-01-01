import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { BillRecord, DiaryEvent, Month } from "../../shared/api/types";
import { formatPaise, toPaise } from "../../shared/money";
import { Button, Card, ErrorText, Field } from "../../shared/ui";
import { Dialog } from "../../shared/ui.Dialog";

const SELECT = "min-h-11 rounded-lg border border-orange-900/30 bg-white px-3 text-base";

const COUNTRIES = {
  india: "India", usa: "United States", uk: "United Kingdom", uae: "UAE",
  canada: "Canada", australia: "Australia", singapore: "Singapore",
};

const KINDS = { booking: "Booking", festival: "Festival", event: "Event", holiday: "Holiday" };

const time = (value: string | null) =>
  value
    ? new Date(value).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })
    : "—";

const dateLabel = (day: string) =>
  new Date(`${day}T00:00`).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "long" });

function shiftMonth(month: string, by: number) {
  const [year, number] = month.split("-").map(Number);
  const moved = new Date(Date.UTC(year, number - 1 + by, 1));
  return moved.toISOString().slice(0, 7);
}

/** Who paid, what was earned and spent, and the days to prepare for. */
export function MoneyTab() {
  const [wanted, setWanted] = useState("");
  const [chosen, setChosen] = useState("");
  const queries = useQueryClient();
  const country = useMutation({
    mutationFn: (value: string) => staffCall("/admin/calendar", { method: "PUT", body: { country: value } }),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["money"] }),
  });
  const month = useQuery({
    queryKey: ["money", wanted],
    queryFn: () => staffCall<Month>(`/admin/money${wanted ? `?month=${wanted}` : ""}`),
    refetchInterval: 15_000,
  });
  if (!month.data) return <p>{month.error?.message ?? "Loading…"}</p>;
  const data = month.data;
  const today = data.days.find((d) => d.day === data.today);
  const left = data.income_paise - data.spend_paise;

  return (
    <div className="grid gap-6">
      <div className="grid gap-3 sm:grid-cols-4">
        {data.today.startsWith(data.month) && (
          <Total label="Earned today" value={formatPaise(today?.income_paise ?? 0)}
            note={`Spent today ${formatPaise(today?.spend_paise ?? 0)}`} />
        )}
        <Total label="Earned this month" value={formatPaise(data.income_paise)} note="Paid bills, with tax" />
        <Total label="Spent this month" value={formatPaise(data.spend_paise)} note="Expenses you added" />
        <Total label={left < 0 ? "Loss this month" : "Left this month"} value={formatPaise(Math.abs(left))}
          note="Earned minus spent" />
      </div>

      <div className="grid max-w-3xl gap-2">
        <label className="flex flex-wrap items-center gap-2 text-sm font-semibold">Festivals and holidays of
          <select value={data.country} disabled={country.isPending} onChange={(e) => country.mutate(e.target.value)} className={SELECT}>
            {Object.entries(COUNTRIES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <ErrorText error={country.error} />
        {!data.festivals.length && <p className="text-sm">No festival list for this month. It may not have loaded.</p>}
        <Calendar data={data} chosen={chosen} onChoose={setChosen}
          onMonth={(by) => setWanted(shiftMonth(data.month, by))} />
      </div>

      {chosen.startsWith(data.month) && (
        <Dialog title={dateLabel(chosen)} onClose={() => setChosen("")}>
          <DayPanel key={chosen} data={data} day={chosen} />
        </Dialog>
      )}
    </div>
  );
}

function Total({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <Card>
      <p className="text-sm font-medium">{label}</p>
      <p className="text-2xl font-bold tabular-nums">{value}</p>
      <p className="text-xs">{note}</p>
    </Card>
  );
}

interface CalendarProps {
  data: Month;
  chosen: string;
  onChoose: (day: string) => void;
  onMonth: (by: number) => void;
}

function Calendar({ data, chosen, onChoose, onMonth }: CalendarProps) {
  const [year, number] = data.month.split("-").map(Number);
  const blanks = (new Date(year, number - 1, 1).getDay() + 6) % 7;
  const length = new Date(year, number, 0).getDate();
  const title = new Date(year, number - 1, 1).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
  return (
    <Card>
      <div className="flex items-center justify-between gap-2">
        <Button quiet aria-label="Month before" onClick={() => onMonth(-1)}>‹</Button>
        <h2 className="text-lg font-bold">{title}</h2>
        <Button quiet aria-label="Month after" onClick={() => onMonth(1)}>›</Button>
      </div>
      <div className="mt-2 grid grid-cols-7 gap-1 text-center text-xs font-semibold">
        {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((name) => <span key={name}>{name}</span>)}
      </div>
      <div className="mt-1 grid grid-cols-7 gap-1">
        {Array.from({ length: blanks }, (_, i) => <span key={`blank-${i}`} />)}
        {Array.from({ length }, (_, i) => {
          const day = `${data.month}-${String(i + 1).padStart(2, "0")}`;
          const total = data.days.find((d) => d.day === day);
          const events = data.events.filter((e) => e.day === day);
          const booked = events.some((e) => e.kind === "booking" && e.full_day);
          const named = data.festivals.filter((f) => f.day === day).map((f) => f.name);
          const marked = events.length > 0 || named.length > 0;
          return (
            <button key={day} type="button" onClick={() => onChoose(day)} aria-pressed={day === chosen}
              aria-label={`${dateLabel(day)}${booked ? ", fully booked" : ""}`}
              className={`grid min-h-14 min-w-0 cursor-pointer content-start rounded-lg border p-0.5 text-left focus-visible:ring-2 focus-visible:ring-orange-600 focus-visible:outline-none ${day === chosen ? "border-orange-900 ring-2 ring-orange-900" : "border-orange-900/15"} ${booked ? "bg-orange-200" : marked ? "bg-amber-100" : "bg-white"}`}>
              <span className={`text-sm font-bold ${day === data.today ? "underline" : ""}`}>{i + 1}</span>
              <span className="truncate text-[10px] leading-tight">{events[0]?.title ?? named[0] ?? ""}</span>
              {!!total?.income_paise && <span className="truncate text-[10px] leading-tight text-green-800">+{Math.round(total.income_paise / 100)}</span>}
              {!!total?.spend_paise && <span className="truncate text-[10px] leading-tight text-red-800">−{Math.round(total.spend_paise / 100)}</span>}
            </button>
          );
        })}
      </div>
      <p className="mt-2 text-xs">Tap a date to see its bills, spending and events. Dark days are booked for the full day. Green is money in, red is money out.</p>
    </Card>
  );
}

function DayPanel({ data, day }: { data: Month; day: string }) {
  const queries = useQueryClient();
  const change = useMutation({
    mutationFn: ({ path, method, body }: { path: string; method: string; body?: unknown }) =>
      staffCall(path, { method, body }),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["money"] }),
  });
  const [problem, setProblem] = useState<Error | null>(null);
  const events = data.events.filter((e) => e.day === day);
  const expenses = data.expenses.filter((e) => e.day === day);
  const named = data.festivals.filter((f) => f.day === day);
  // A bill belongs to the day it was paid, or started if nobody has paid yet. India time.
  const bills = data.bills.filter(
    (b) => new Date(b.paid_at ?? b.started_at).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" }) === day,
  );
  const totals = data.days.find((d) => d.day === day);

  const fields = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    return Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
  };

  return (
    <div className="grid content-start gap-4">
      {named.map((f) => <p key={f.name} className="rounded-lg bg-amber-100 p-2 text-sm font-semibold">{f.name}</p>)}
      <p className="flex flex-wrap gap-4 text-sm font-semibold">
        <span className="text-green-800">Earned {formatPaise(totals?.income_paise ?? 0)}</span>
        <span className="text-red-800">Spent {formatPaise(totals?.spend_paise ?? 0)}</span>
      </p>
      <Bills bills={bills} />
      <ErrorText error={problem ?? change.error} />

      {events.map((event) => (
        <EventCard key={event.id} event={event}
          onRemove={() => window.confirm(`Remove ${event.title}?`) &&
            change.mutate({ path: `/admin/events/${event.id}`, method: "DELETE" })} />
      ))}

      <Card>
        <h3 className="font-bold">Money spent</h3>
        {!expenses.length && <p className="text-sm">Nothing added for this day.</p>}
        {expenses.map((row) => (
          <p key={row.id} className="mt-1 flex items-center justify-between gap-2 text-sm">
            <span className="min-w-0 wrap-anywhere">{row.title} <span className="capitalize opacity-70">· {row.kind}</span></span>
            <span className="flex shrink-0 items-center gap-2 tabular-nums">
              {formatPaise(row.amount_paise)}
              <button type="button" aria-label={`Remove ${row.title}`} className="min-h-9 min-w-9 cursor-pointer underline"
                onClick={() => window.confirm(`Remove ${row.title}?`) &&
                  change.mutate({ path: `/admin/expenses/${row.id}`, method: "DELETE" })}>✕</button>
            </span>
          </p>
        ))}
        <details className="mt-3">
        <summary className="flex min-h-11 cursor-pointer items-center font-semibold underline">Add an expense</summary>
        <form className="mt-1 grid gap-2" onSubmit={(e) => {
          const form = e.currentTarget;
          const values = fields(e);
          const amount = toPaise(values.amount);
          if (!amount) return setProblem(new Error("Enter the amount in rupees, such as 450"));
          setProblem(null);
          change.mutate(
            { path: "/admin/expenses", method: "POST", body: { day, title: values.title, kind: values.kind, amount_paise: amount } },
            { onSuccess: () => form.reset() },
          );
        }}>
          <Field label="What was bought or paid" name="title" required maxLength={120} placeholder="Vegetables from the market" />
          <Field label="Amount (₹)" name="amount" inputMode="decimal" required />
          <label className="grid gap-1 text-sm font-medium">Type
            <select name="kind" className={SELECT}>
              <option value="market">Market shopping</option>
              <option value="staff">Staff pay</option>
              <option value="gas">Gas and power</option>
              <option value="rent">Rent</option>
              <option value="other">Other</option>
            </select>
          </label>
          <Button disabled={change.isPending}>Add expense</Button>
        </form>
        </details>
      </Card>

      <Card>
        <details>
        <summary className="flex min-h-11 cursor-pointer items-center font-bold underline">Add a booking or event</summary>
        <form className="mt-2 grid gap-2" onSubmit={(e) => {
          const form = e.currentTarget;
          const values = fields(e);
          change.mutate(
            {
              path: "/admin/events", method: "POST",
              body: {
                day, title: values.title, kind: values.kind,
                full_day: values.full_day === "on",
                guests: values.guests ? Number(values.guests) : null,
                staff_note: values.staff_note, food_note: values.food_note,
              },
            },
            { onSuccess: () => form.reset() },
          );
        }}>
          <label className="grid gap-1 text-sm font-medium">What is it
            <select name="kind" className={SELECT}>
              {Object.entries(KINDS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
          <Field label="Name" name="title" required maxLength={120} placeholder="Sharma birthday, Diwali…" />
          <label className="flex min-h-9 items-center gap-3 text-sm font-medium">
            <input type="checkbox" name="full_day" className="size-5" />Booked for the full day
          </label>
          <Field label="Guests expected" name="guests" type="number" min={1} max={10000} />
          <Field label="Staff needed" name="staff_note" maxLength={300} placeholder="2 extra waiters" />
          <Field label="Food to prepare" name="food_note" maxLength={300} placeholder="Gulab jamun for 60" />
          <Button disabled={change.isPending}>Add to calendar</Button>
        </form>
        </details>
      </Card>
    </div>
  );
}

export function EventCard({ event, onRemove }: { event: DiaryEvent; onRemove?: () => void }) {
  return (
    <Card>
      <p className="font-bold wrap-anywhere">{event.title}</p>
      <p className="text-sm">
        {KINDS[event.kind]}{event.full_day && " · full day"}{event.guests && ` · ${event.guests} guests`}
      </p>
      {event.staff_note && <p className="text-sm"><strong>Staff:</strong> {event.staff_note}</p>}
      {event.food_note && <p className="text-sm"><strong>Food:</strong> {event.food_note}</p>}
      {onRemove && <Button quiet className="mt-2" onClick={onRemove}>Remove</Button>}
    </Card>
  );
}

function Bills({ bills }: { bills: BillRecord[] }) {
  return (
    <section aria-label="Bills and payments">
      <h3 className="font-bold">Bills and payments ({bills.length})</h3>
      {!bills.length && <p className="text-sm">No bills on this day.</p>}
      <div className="mt-2 grid gap-2">
        {bills.map((bill) => (
          <Card key={bill.id}>
            <p className="flex justify-between gap-2 font-bold">
              <span>Table {bill.table}{bill.payer && ` · ${bill.payer}`}</span>
              <span className="tabular-nums">{formatPaise(bill.total_paise)}</span>
            </p>
            <p className={`text-sm font-semibold ${bill.status === "paid" ? "text-green-800" : "text-red-800"}`}>
              {bill.status === "paid" ? `Paid by ${bill.method === "upi" ? "UPI" : bill.method}` : "Not paid yet"}
            </p>
            <p className="text-xs">Bill {bill.number}</p>
            <p className="text-xs">Started by {bill.started_by} · {time(bill.started_at)}</p>
            {bill.status === "paid" && (
              <p className="text-xs">Money taken by {bill.received_by ?? "staff"} · {time(bill.paid_at)}</p>
            )}
          </Card>
        ))}
      </div>
    </section>
  );
}
