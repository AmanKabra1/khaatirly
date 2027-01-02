import { useEffect, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import QRCode from "qrcode";
import { staffCall, staffStore } from "../../shared/api/client";
import type { Diet, Item, Menu, Option, Staff, Table, ProfileEdit } from "../../shared/api/types";
import { formatPaise, toPaise } from "../../shared/money";
import { Button, Card, DietMark, ErrorText, Field } from "../../shared/ui";
import { ActivityTab } from "./ActivityTab";
import { BillingTab } from "./BillingTab";
import { FloorTab } from "./FloorTab";
import { HomeTab, useNeeds } from "./HomeTab";
import { byArea } from "../../shared/areas";
import { ImportMenu } from "./import/ImportMenu";
import { MoneyTab } from "./MoneyTab";
import { OffersTab } from "./OffersTab";
import { WifiTab } from "./WifiTab";

type Request = { path: string; method: string; body?: unknown };

function useChange() {
  const queries = useQueryClient();
  return useMutation({
    mutationFn: ({ path, ...options }: Request) => staffCall(path, options),
    onSuccess: () => queries.invalidateQueries(),
  });
}

const values = (event: FormEvent<HTMLFormElement>) => {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
};

export function OwnerPage() {
  const [tab, setTab] = useState<"Home" | "Floor" | "Staff activity" | "Menu" | "Offers & gifts" | "Tables" | "Staff" | "Wi-Fi" | "Billing" | "Money & calendar">("Home");
  const { total } = useNeeds();
  return (
    <>
      <div className="mb-4 flex flex-wrap gap-2 print:hidden">
        {(["Home", "Floor", "Staff activity", "Menu", "Offers & gifts", "Tables", "Staff", "Wi-Fi", "Billing", "Money & calendar"] as const).map((name) => (
          <Button key={name} quiet={tab !== name} onClick={() => setTab(name)}>
            {name}{" "}
            {name === "Home" && total > 0 && (
              <span className="ml-1 rounded-full bg-red-700 px-2 text-xs text-white">{total}</span>
            )}
          </Button>
        ))}
      </div>
      {tab === "Home" ? <HomeTab /> : tab === "Floor" ? <FloorTab /> : tab === "Staff activity" ? <ActivityTab /> : tab === "Menu" ? <MenuTab /> : tab === "Offers & gifts" ? <OffersTab /> : tab === "Tables" ? <TablesTab /> : tab === "Staff" ? <StaffTab /> : tab === "Wi-Fi" ? <WifiTab /> : tab === "Billing" ? <BillingTab /> : <MoneyTab />}
    </>
  );
}

/** "Cheese 30, Butter 20.50" to add-ons. Returns null if a price is missing. */
function parseOptions(text: string): Option[] | null {
  const options: Option[] = [];
  for (const part of text.split(",").map((p) => p.trim()).filter(Boolean)) {
    const match = part.match(/^(.+?)\s+([\d.]+)$/);
    const price = match && toPaise(match[2]);
    if (!match || price === null) return null;
    options.push({ name: match[1], price_paise: price });
  }
  return options;
}

function MenuTab() {
  const menu = useQuery({ queryKey: ["admin-menu"], queryFn: () => staffCall<Menu>("/admin/menu") });
  const change = useChange();
  const [editing, setEditing] = useState<Item | null>(null);
  const [problem, setProblem] = useState<Error | null>(null);
  const [scanning, setScanning] = useState(false);
  if (!menu.data) return <p>{menu.error?.message ?? "Loading…"}</p>;
  const { categories, items } = menu.data;
  if (scanning) return <ImportMenu onClose={() => setScanning(false)} />;

  const saveItem = (event: FormEvent<HTMLFormElement>) => {
    const form = event.currentTarget;
    const data = values(event);
    const price = toPaise(data.price);
    const options = parseOptions(data.options);
    if (price === null) return setProblem(new Error("Enter a price such as 240 or 240.50"));
    if (!options) return setProblem(new Error("Write add-ons like: Cheese 30, Butter 20"));
    setProblem(null);
    change.mutate(
      {
        path: editing ? `/admin/items/${editing.id}` : "/admin/items",
        method: editing ? "PUT" : "POST",
        body: {
          category_id: data.category_id,
          name: data.name,
          description: data.description,
          price_paise: price,
          diet: data.diet as Diet,
          allergens: data.allergens.split(",").map((a) => a.trim()).filter(Boolean),
          options,
          sold_out: editing?.sold_out ?? false,
        },
      },
      { onSuccess: () => { form.reset(); setEditing(null); } },
    );
  };
  const remove = (path: string, name: string) =>
    window.confirm(`Delete ${name}?`) && change.mutate({ path, method: "DELETE" });

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6 lg:grid-cols-[20rem_minmax(0,1fr)]">
      <Card className="flex flex-wrap items-center justify-between gap-3 bg-gradient-to-r from-orange-100 to-amber-50 lg:col-span-2">
        <div>
          <h2 className="text-lg font-bold">Have an old or handwritten menu?</h2>
          <p className="text-sm">Take a photo, check the items, and add them all at once.</p>
        </div>
        <Button onClick={() => setScanning(true)}>Scan menu</Button>
      </Card>
      <div className="grid content-start gap-4">
        <Card>
          <form className="grid gap-2" onSubmit={(e) => {
            const form = e.currentTarget;
            const { name } = values(e);
            change.mutate({ path: "/admin/categories", method: "POST", body: { name, position: categories.length } },
              { onSuccess: () => form.reset() });
          }}>
            <Field label="New category" name="name" required maxLength={60} />
            <Button>Add category</Button>
          </form>
        </Card>
        {!!categories.length && (
          <Card>
            <form key={editing?.id ?? "new"} onSubmit={saveItem} className="grid gap-2">
              <h2 className="font-bold">{editing ? "Edit item" : "New item"}</h2>
              <label className="grid gap-1 text-sm font-medium">Category
                <select name="category_id" defaultValue={editing?.category_id}
                  className="min-h-11 rounded-lg border border-orange-900/30 bg-white px-2">
                  {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </label>
              <Field label="Name" name="name" required maxLength={80} defaultValue={editing?.name} />
              <Field label="Price (₹)" name="price" inputMode="decimal" required
                defaultValue={editing ? editing.price_paise / 100 : ""} />
              <label className="grid gap-1 text-sm font-medium">Food type
                <select name="diet" defaultValue={editing?.diet ?? "veg"}
                  className="min-h-11 rounded-lg border border-orange-900/30 bg-white px-2">
                  <option value="veg">Veg</option><option value="jain">Jain</option>
                  <option value="egg">Egg</option><option value="nonveg">Non-veg</option>
                </select>
              </label>
              <Field label="Description" name="description" maxLength={300} defaultValue={editing?.description} />
              <Field label="Allergens (comma separated)" name="allergens" defaultValue={editing?.allergens.join(", ")} />
              <Field label="Add-ons (Cheese 30, Butter 20)" name="options"
                defaultValue={editing?.options.map((o) => `${o.name} ${o.price_paise / 100}`).join(", ")} />
              <ErrorText error={problem ?? change.error} />
              <Button disabled={change.isPending}>{editing ? "Save" : "Add item"}</Button>
              {editing && <Button type="button" quiet onClick={() => setEditing(null)}>Stop editing</Button>}
            </form>
          </Card>
        )}
      </div>
      <div className="grid grid-cols-[minmax(0,1fr)] content-start gap-6">
        <ErrorText error={change.error} />
        {categories.map((category) => (
          <section key={category.id}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="min-w-0 text-lg font-bold wrap-anywhere">{category.name}</h2>
              <Button quiet onClick={() => remove(`/admin/categories/${category.id}`, category.name)}>Delete category</Button>
            </div>
            <label className="mt-1 flex flex-wrap items-center gap-2 text-sm">
              Kitchen counter (only for big kitchens)
              <input key={category.station} defaultValue={category.station ?? ""} maxLength={30} placeholder="Tandoor, Drinks…"
                onBlur={(e) => e.target.value !== (category.station ?? "") &&
                  change.mutate({ path: `/admin/categories/${category.id}/station`, method: "PUT", body: { station: e.target.value } })}
                className="min-h-10 rounded-lg border border-orange-900/30 bg-white px-3" />
            </label>
            {items.filter((i) => i.category_id === category.id).map((item) => (
              <Card key={item.id} className="mt-2 flex flex-wrap items-center justify-between gap-2">
                <span className="min-w-0 wrap-anywhere"><DietMark diet={item.diet} /> <strong>{item.name}</strong> · {formatPaise(item.price_paise)}</span>
                <span className="flex gap-2">
                  <Button quiet={!item.sold_out} onClick={() => change.mutate({
                    path: `/admin/items/${item.id}`, method: "PUT", body: { ...item, sold_out: !item.sold_out },
                  })}>{item.sold_out ? "Sold out" : "Available"}</Button>
                  <Button quiet onClick={() => setEditing(item)}>Edit</Button>
                  <Button quiet onClick={() => remove(`/admin/items/${item.id}`, item.name)}>Delete</Button>
                </span>
              </Card>
            ))}
          </section>
        ))}
      </div>
    </div>
  );
}

function QrCard({ table, name, onNewPin }: { table: Table; name: string; onNewPin: () => void }) {
  const [image, setImage] = useState("");
  const link = `${location.origin}/t/${table.qr_token}`;
  useEffect(() => {
    void QRCode.toDataURL(link, { width: 400, margin: 1 }).then(setImage);
  }, [link]);
  return (
    <Card className="break-inside-avoid text-center">
      <p className="font-bold">{name} · {table.label}</p>
      {image && <img src={image} alt={`QR code for table ${table.label}`} className="mx-auto w-full max-w-48" />}
      <p className="text-sm">Scan to order</p>
      {table.card_pin && (
        <>
          <p className="text-sm">Table PIN <strong className="text-2xl tracking-widest">{table.card_pin}</strong></p>
          <button type="button" onClick={onNewPin} className="mx-auto block min-h-9 cursor-pointer text-xs underline print:hidden">
            New PIN
          </button>
        </>
      )}
      <a href={link} className="text-xs underline print:hidden">Open guest page</a>
    </Card>
  );
}

const FLOORS = ["Ground floor", "First floor", "Second floor", "Rooftop", "Garden"];

function TablesTab() {
  const tables = useQuery({ queryKey: ["tables"], queryFn: () => staffCall<Table[]>("/floor/tables") });
  const change = useChange();
  const local = ["localhost", "127.0.0.1"].includes(location.hostname);
  const areas = [...new Set([...FLOORS, ...(tables.data?.map((t) => t.area).filter(Boolean) ?? [])])];
  return (
    <>
      {local && (
        <p className="mb-3 rounded-lg bg-amber-100 p-3 text-sm print:hidden">
          These QR codes point to this computer only. To scan with a phone, open this page using the
          computer's network address.
        </p>
      )}
      <form className="mb-4 flex flex-wrap items-end gap-2 print:hidden" onSubmit={(e) => {
        const form = e.currentTarget;
        const { label, area } = values(e);
        change.mutate({ path: "/admin/tables", method: "POST", body: { label, area } }, { onSuccess: () => form.reset() });
      }}>
        <Field label="New table name" name="label" required maxLength={20} />
        <Field label="Floor or area (optional)" name="area" maxLength={30} list="areas" />
        <datalist id="areas">
          {areas.map((a) => <option key={a} value={a} />)}
        </datalist>
        <Button>Add table</Button>
        <Button type="button" quiet onClick={() => window.print()}>Print QR cards</Button>
        <div className="flex w-full flex-wrap items-center gap-2">
          <span className="text-sm">Tap a floor, or type your own:</span>
          {areas.map((a) => (
            <Button key={a} type="button" quiet onClick={(e) => {
              const field = e.currentTarget.form?.elements.namedItem("area");
              if (field instanceof HTMLInputElement) field.value = a;
            }}>{a}</Button>
          ))}
        </div>
      </form>
      <ErrorText error={tables.error ?? change.error} />
      {byArea(tables.data ?? []).map(([area, rows]) => (
      <section key={area} aria-label={area || "Tables"} className="mb-4">
      {area && <h2 className="mb-2 text-lg font-bold">{area}</h2>}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {rows.map((t) => <div key={t.id} className="grid content-start gap-1"><QrCard table={t} name={staffStore.read()?.restaurant_name ?? ""}
          onNewPin={() => window.confirm(`Change the PIN of ${t.label}? Print its card again after this.`) &&
            change.mutate({ path: `/admin/tables/${t.id}/pin`, method: "POST" })} />
          <input aria-label={`Floor or area of table ${t.label}`} placeholder="Floor or area" list="areas"
            defaultValue={t.area} maxLength={30} key={t.area}
            onBlur={(e) => e.target.value !== t.area &&
              change.mutate({ path: `/admin/tables/${t.id}/area`, method: "PUT", body: { area: e.target.value } })}
            className="min-h-10 rounded-lg border border-orange-900/30 bg-white px-3 text-sm print:hidden" />
        </div>)}
      </div>
      </section>
      ))}
    </>
  );
}

const fieldName: Record<string, string> = { name: "name", phone: "mobile number" };

/** What this person changed in their own profile, newest first. */
function StaffChanges({ changes }: { changes: ProfileEdit[] }) {
  if (!changes.length) return null;
  return (
    <details className="text-sm">
      <summary className="min-h-11 cursor-pointer content-center font-medium text-orange-800">
        Changed by them ({changes.length})
      </summary>
      <ul className="grid gap-1">
        {changes.map((change) => (
          <li key={change.at + change.field}>
            {new Date(change.at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}: {fieldName[change.field] ?? change.field}{" "}
            {change.old || "(empty)"} → <strong>{change.new || "(empty)"}</strong>
          </li>
        ))}
      </ul>
    </details>
  );
}

function StaffTab() {
  const staff = useQuery({ queryKey: ["staff"], queryFn: () => staffCall<Staff[]>("/admin/staff") });
  const change = useChange();
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-4 lg:grid-cols-[20rem_minmax(0,1fr)]">
      <div className="grid gap-3">
      <p className="text-sm">Staff sign in with restaurant code <strong>{staffStore.read()?.restaurant_code}</strong>.</p>
      <Card>
        <form className="grid gap-2" onSubmit={(e) => {
          const form = e.currentTarget;
          change.mutate({ path: "/admin/staff", method: "POST", body: values(e) }, { onSuccess: () => form.reset() });
        }}>
          <label className="grid gap-1 text-sm font-medium">
            Role
            <select name="role" className="min-h-11 rounded-lg border border-orange-900/30 bg-white px-3 text-base">
              <option value="waiter">Waiter</option>
              <option value="kitchen">Kitchen</option>
            </select>
          </label>
          <Field label="Name" name="name" required maxLength={60} />
          <Field label="Login name (small letters)" name="login" required pattern="[a-z0-9._\-]{2,30}" autoCapitalize="none" />
          <Field label="6-digit PIN" name="pin" type="password" autoComplete="new-password" required pattern="\d{6}" inputMode="numeric" />
          <ErrorText error={change.error} />
          <Button>Add staff member</Button>
        </form>
      </Card>
      </div>
      <div className="grid content-start gap-3">
      <h2 className="text-lg font-bold">Your staff ({staff.data?.length ?? 0})</h2>
      {staff.data?.map((member) => (
        <Card key={member.id} className="flex items-center justify-between gap-3">
          <div className="min-w-0 wrap-anywhere">
            <p><strong>{member.name}</strong> · {member.login} · <span className="capitalize">{member.role}</span></p>
            {member.phone && <p className="text-sm">Mobile: <a className="underline" href={`tel:${member.phone}`}>{member.phone}</a></p>}
            <StaffChanges changes={member.changes} />
          </div>
          <Button quiet onClick={() => window.confirm(`Remove ${member.name}?`) &&
            change.mutate({ path: `/admin/staff/${member.id}`, method: "DELETE" })}>Remove</Button>
        </Card>
      ))}
      </div>
    </div>
  );
}
