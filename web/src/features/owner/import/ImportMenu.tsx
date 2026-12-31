import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { staffCall } from "../../../shared/api/client";
import type { Diet } from "../../../shared/api/types";
import { toPaise } from "../../../shared/money";
import { Button, Card, DietMark, ErrorText } from "../../../shared/ui";
import { prepareImage, readOnDevice } from "./image";
import { parseMenuText, type Draft } from "./parseMenu";

interface Found {
  items: { category: string; name: string; price_rupees: number | null; diet: Diet; description: string }[];
}
interface Result { added: number; skipped: string[] }

const SENT_TO = { groq: "Groq", claude: "Anthropic" };
const STEPS = ["Add your menu", "Check the items", "Done"];
const box = "min-h-11 w-full min-w-0 rounded-lg border border-orange-900/25 bg-white px-3 text-base";
const ready = (d: Draft) => !!d.name.trim() && !!d.category.trim() && toPaise(d.price) !== null;

export function ImportMenu({ onClose }: { onClose: () => void }) {
  const queries = useQueryClient();
  const reader = useQuery({
    queryKey: ["reader"],
    queryFn: () => staffCall<{ provider: "groq" | "claude" | null }>("/admin/menu-import"),
  });
  const [image, setImage] = useState("");
  const [text, setText] = useState("");
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [progress, setProgress] = useState(0);
  const [checked, setChecked] = useState(false);
  const [preview, setPreview] = useState(false);

  const found = (items: Draft[]) => {
    if (!items.length) {
      throw new Error("No items with prices were found. Try a clearer photo, or type the menu");
    }
    setDrafts(items);
    setChecked(false);
  };
  const scan = useMutation({
    mutationFn: async () => {
      if (!reader.data?.provider) return found(parseMenuText(await readOnDevice(image, setProgress)));
      const [, media_type, data] = image.match(/^data:(.+?);base64,(.*)$/)!;
      const reply = await staffCall<Found>("/admin/menu-import/read", {
        method: "POST",
        body: { media_type, data },
      });
      found(reply.items.map((i) => ({ ...i, price: i.price_rupees === null ? "" : String(i.price_rupees) })));
    },
  });
  const typed = useMutation({ mutationFn: async () => found(parseMenuText(text)) });
  const pick = useMutation({
    mutationFn: async (file: File) => {
      scan.reset();
      setImage(await prepareImage(file));
    },
  });
  const publish = useMutation({
    mutationFn: () =>
      staffCall<Result>("/admin/menu-import/publish", {
        method: "POST",
        body: {
          items: drafts.map((d) => ({
            category: d.category.trim(),
            name: d.name.trim(),
            price_paise: toPaise(d.price),
            diet: d.diet,
            description: d.description,
          })),
        },
      }),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["admin-menu"] }),
  });

  const step = publish.data ? 2 : drafts.length ? 1 : 0;
  const missing = drafts.filter((d) => !ready(d)).length;
  const replace = (next: Draft[]) => {
    setDrafts(next);
    setChecked(false);
  };
  const change = (index: number, part: Partial<Draft>) =>
    replace(drafts.map((d, i) => (i === index ? { ...d, ...part } : d)));

  return (
    <section aria-label="Scan your menu" className="mx-auto grid max-w-4xl grid-cols-[minmax(0,1fr)] gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-bold">Scan your menu</h2>
        <Button quiet onClick={onClose}>Back to menu</Button>
      </div>
      <ol className="grid grid-cols-3 gap-2 text-sm font-medium">
        {STEPS.map((label, i) => (
          <li key={label} aria-current={i === step ? "step" : undefined}
            className={`border-t-4 pt-2 ${i <= step ? "border-orange-800" : "border-orange-900/15 opacity-60"}`}>
            {i + 1}. {label}
          </li>
        ))}
      </ol>

      {step === 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          <Card className="grid content-start gap-3">
            <h3 className="font-bold">Photo of an old menu or a written page</h3>
            <label onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const file = e.dataTransfer.files[0];
                if (file) pick.mutate(file);
              }}
              className="grid min-h-48 cursor-pointer place-items-center rounded-xl border-2 border-dashed border-orange-900/30 bg-orange-50/60 p-3 text-center text-sm focus-within:ring-2 focus-within:ring-orange-700">
              {image ? (
                <span className="relative block overflow-hidden rounded-lg">
                  <img src={image} alt="Chosen menu" className="max-h-72" />
                  {scan.isPending && <span aria-hidden className="scan-line" />}
                </span>
              ) : (
                <span>
                  <strong className="block text-base">Take or choose a photo</strong>
                  Flat page, good light, straight from above
                </span>
              )}
              <input type="file" accept="image/*" className="sr-only" aria-label="Menu photo"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) pick.mutate(file);
                }} />
            </label>
            <ErrorText error={pick.error ?? scan.error} />
            <Button disabled={!image || scan.isPending || !reader.data} onClick={() => scan.mutate()}>
              {scan.isPending
                ? `Reading… ${reader.data?.provider ? "" : `${Math.round(progress * 100)}%`}`
                : "Read this menu"}
            </Button>
            <p className="text-xs opacity-75">
              {reader.data?.provider
                ? `Read by AI. The photo is sent to ${SENT_TO[reader.data.provider]} to be read.`
                : "Free reader, runs on this device. It works best on clear printed menus and poorly on handwriting."}
            </p>
          </Card>
          <Card className="grid content-start gap-3">
            <h3 className="font-bold">Or type or paste it</h3>
            <textarea aria-label="Menu text" rows={9} value={text} onChange={(e) => setText(e.target.value)}
              placeholder={"Starters\nPaneer Tikka 240\nChicken 65 280"} className={`${box} py-2`} />
            <ErrorText error={typed.error} />
            <Button quiet disabled={!text.trim()} onClick={() => typed.mutate()}>Use this text</Button>
          </Card>
        </div>
      )}

      {step === 1 && (
        <>
          <p className="rounded-lg bg-amber-100 p-3 text-sm">
            Check every price and every veg or non-veg mark. Reading can be wrong, and nothing is
            saved until you add the items.
          </p>
          <div className="flex gap-2">
            <Button quiet={preview} onClick={() => setPreview(false)}>Edit items</Button>
            <Button quiet={!preview} onClick={() => setPreview(true)}>Preview menu</Button>
          </div>
          {preview && <MenuPreview drafts={drafts} />}
          <div hidden={preview} className={image ? "grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-[18rem_minmax(0,1fr)]" : "grid grid-cols-[minmax(0,1fr)] gap-4"}>
            {image && (
              <img src={image} alt="Your menu" className="w-full rounded-xl border lg:sticky lg:top-20 lg:self-start" />
            )}
            <div className="grid grid-cols-[minmax(0,1fr)] content-start gap-2">
              {drafts.map((d, i) => (
                <Card key={i} className={`grid grid-cols-[minmax(0,1fr)] gap-2 sm:grid-cols-[minmax(0,1fr)_7rem] ${ready(d) ? "" : "border-red-600!"}`}>
                  <input aria-label={`Item ${i + 1} name`} value={d.name} maxLength={80}
                    onChange={(e) => change(i, { name: e.target.value })} className={`${box} font-semibold`} />
                  <input aria-label={`Item ${i + 1} price in rupees`} value={d.price} inputMode="decimal"
                    placeholder="Price ₹" onChange={(e) => change(i, { price: e.target.value })} className={box} />
                  <input aria-label={`Item ${i + 1} category`} value={d.category} maxLength={60}
                    onChange={(e) => change(i, { category: e.target.value })} className={box} />
                  <select aria-label={`Item ${i + 1} food type`} value={d.diet}
                    onChange={(e) => change(i, { diet: e.target.value as Diet })} className={box}>
                    <option value="veg">Veg</option><option value="jain">Jain</option>
                    <option value="egg">Egg</option><option value="nonveg">Non-veg</option>
                  </select>
                  <button type="button" className="min-h-9 cursor-pointer justify-self-start text-sm underline"
                    onClick={() => replace(drafts.filter((_, n) => n !== i))}>
                    Remove
                  </button>
                </Card>
              ))}
            </div>
          </div>
          <Card className="sticky bottom-3 grid gap-2 shadow-lg">
            <label className="flex min-h-9 items-center gap-2 text-sm font-medium">
              <input type="checkbox" className="size-5" checked={checked}
                onChange={(e) => setChecked(e.target.checked)} />
              I checked the prices and the veg or non-veg marks
            </label>
            {missing > 0 && <p className="text-sm text-red-700">{missing} item(s) need a name, category or price.</p>}
            <ErrorText error={publish.error} />
            <div className="flex flex-wrap gap-2">
              <Button quiet onClick={() => setDrafts([])}>Start again</Button>
              <Button className="flex-1" disabled={!checked || missing > 0 || publish.isPending}
                onClick={() => publish.mutate()}>
                Add {drafts.length} item(s) to menu
              </Button>
            </div>
          </Card>
        </>
      )}

      {publish.data && (
        <Card className="grid gap-3 text-center">
          <h3 className="text-xl font-bold">{publish.data.added} item(s) added</h3>
          {!!publish.data.skipped.length && (
            <p className="text-sm">Already on the menu, so left unchanged: {publish.data.skipped.join(", ")}</p>
          )}
          <Button onClick={onClose}>See the menu</Button>
        </Card>
      )}
    </section>
  );
}

/** The drafts laid out the way a printed menu card looks. */
function MenuPreview({ drafts }: { drafts: Draft[] }) {
  const categories = [...new Set(drafts.map((d) => d.category.trim()))];
  return (
    <div className="rounded-3xl border-4 border-double border-orange-900/30 bg-gradient-to-b from-amber-50 to-white p-5 shadow-lg sm:p-8">
      {categories.map((category) => (
        <section key={category} className="mb-6 last:mb-0">
          <h3 className="mb-3 text-center font-serif text-2xl font-bold tracking-wide text-orange-900">
            {category}
          </h3>
          <ul className="grid gap-x-10 gap-y-2 sm:grid-cols-2">
            {drafts.filter((d) => d.category.trim() === category).map((d, i) => (
              <li key={i} className="flex items-baseline gap-2">
                <DietMark diet={d.diet} />
                <span className="font-medium">{d.name}</span>
                <span aria-hidden className="flex-1 border-b border-dotted border-orange-900/30" />
                <span className="font-semibold">{d.price ? `₹${d.price}` : "—"}</span>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
