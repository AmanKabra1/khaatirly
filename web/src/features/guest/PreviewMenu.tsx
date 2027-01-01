import { useQuery } from "@tanstack/react-query";
import { call } from "../../shared/api/client";
import type { Menu } from "../../shared/api/types";
import { formatPaise } from "../../shared/money";
import { Button, DietMark, ErrorText } from "../../shared/ui";

/** Reading the menu without sitting down. No table is opened and nothing is saved. */
export function PreviewMenu({ qr, onOrder }: { qr: string; onOrder: () => void }) {
  const menu = useQuery({
    queryKey: ["preview", qr],
    queryFn: () => call<Menu>(`/guest/preview/${encodeURIComponent(qr)}`),
  });
  if (!menu.data) {
    return (
      <div className="p-6">
        {menu.error ? <ErrorText error={menu.error} /> : <p>Loading the menu…</p>}
        <Button quiet onClick={onOrder}>Back</Button>
      </div>
    );
  }
  const { restaurant_name, categories, items } = menu.data;
  return (
    <main className="mx-auto max-w-2xl p-4 pb-28">
      <header className="awning -mx-4 -mt-4 mb-4 px-5 py-6 text-center sm:rounded-t-2xl">
        <h1 className="text-3xl font-semibold wrap-anywhere">{restaurant_name}</h1>
        <p className="text-sm">Menu only. Nothing is ordered or saved.</p>
      </header>
      {categories.map((category) => (
        <section key={category.id} className="mt-6">
          <h2 className="text-center text-2xl font-semibold text-orange-900">{category.name}</h2>
          <div className="divide-y divide-orange-900/10">
            {items.filter((i) => i.category_id === category.id).map((item) => (
              <article key={item.id} className="py-3">
                <p className="flex items-baseline gap-2 text-lg font-semibold">
                  <DietMark diet={item.diet} />
                  <span className="min-w-0 flex-1 wrap-anywhere">{item.name}</span>
                  <span className="shrink-0 tabular-nums">{formatPaise(item.price_paise)}</span>
                </p>
                {item.description && <p className="text-sm opacity-75">{item.description}</p>}
                {item.sold_out && <p className="text-sm font-semibold">Sold out today</p>}
              </article>
            ))}
          </div>
        </section>
      ))}
      <div className="fixed inset-x-0 bottom-0 border-t border-orange-900/20 bg-orange-50 p-3">
        <Button className="mx-auto block w-full max-w-md" onClick={onOrder}>I want to order</Button>
      </div>
    </main>
  );
}
