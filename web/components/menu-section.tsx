"use client";

import { Flame, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { useStore } from "./providers";
import { QtyButton, VegMark } from "./ui";
import { t } from "@/lib/i18n";
import { inr } from "@/lib/orders";
import { CATEGORIES, CategoryId, MENU, isBestseller } from "@/lib/menu";

export function MenuSection() {
  const { lang } = useStore();
  const [cat, setCat] = useState<CategoryId | "all">("all");
  const [q, setQ] = useState("");
  const [vegOnly, setVegOnly] = useState(false);

  const items = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return MENU.filter((m) => (cat === "all" || m.category === cat) && (!vegOnly || m.veg)).filter(
      (m) =>
        !needle ||
        Object.values(m.name).some((n) => n.toLowerCase().includes(needle)) ||
        m.desc.toLowerCase().includes(needle),
    );
  }, [cat, q, vegOnly]);

  const grouped = CATEGORIES.map((c) => ({ ...c, items: items.filter((i) => i.category === c.id) })).filter(
    (g) => g.items.length,
  );

  return (
    <section id="menu" className="scroll-mt-16 border-y border-line bg-paper">
      <div className="mx-auto max-w-6xl px-4 py-14">
        <h2 className="font-display text-3xl font-bold">{t("menuTitle", lang)}</h2>

        <div className="sticky top-16 z-20 -mx-4 mt-5 border-b border-line bg-paper/95 px-4 pb-3 pt-3 backdrop-blur">
          <div className="flex flex-wrap items-center gap-3">
            <label className="relative min-w-56 flex-1">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder={t("search", lang)}
                className="h-10 w-full rounded-lg border border-line bg-cream/50 pl-9 pr-3 text-sm outline-none focus:border-saffron"
              />
            </label>
            <label className="flex cursor-pointer select-none items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={vegOnly}
                onChange={(e) => setVegOnly(e.target.checked)}
                className="h-4 w-4 accent-leaf"
              />
              <VegMark veg size={13} /> {t("vegOnly", lang)}
            </label>
          </div>
          <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto">
            {[{ id: "all" as const, name: { en: t("all", "en"), hi: t("all", "hi"), gu: t("all", "gu") } }, ...CATEGORIES].map(
              (c) => (
                <button
                  key={c.id}
                  onClick={() => setCat(c.id)}
                  className={`shrink-0 rounded-full border px-3.5 py-1.5 text-sm transition ${
                    cat === c.id ? "border-ink bg-ink text-white" : "border-line bg-white text-muted hover:text-ink"
                  }`}
                >
                  {c.name[lang]}
                </button>
              ),
            )}
          </div>
        </div>

        {grouped.length === 0 && <p className="py-12 text-center text-muted">{t("noResults", lang)}</p>}

        {grouped.map((g) => (
          <div key={g.id} className="mt-8">
            <h3 className="mb-3 text-sm font-semibold uppercase tracking-widest text-muted">{g.name[lang]}</h3>
            <div className="grid gap-3 md:grid-cols-2">
              {g.items.map((m) => (
                <article key={m.id} className="flex items-center gap-4 rounded-xl border border-line bg-white p-4">
                  <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-xl bg-cream text-3xl">
                    {m.emoji}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <VegMark veg={m.veg} size={13} />
                      {isBestseller(m) && (
                        <span className="rounded bg-saffron/15 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-saffron-dark">
                          {t("bestseller", lang)}
                        </span>
                      )}
                      {m.spicy && (
                        <span className="inline-flex items-center gap-0.5 text-[11px] text-chili" title={t("spicy", lang)}>
                          <Flame size={12} />
                        </span>
                      )}
                      {m.jain && <span className="text-[10px] text-muted">· {t("jain", lang)}</span>}
                    </div>
                    <h4 className="mt-0.5 font-semibold">{m.name[lang]}</h4>
                    {lang !== "en" && <p className="text-xs text-muted">{m.name.en}</p>}
                    <p className="line-clamp-1 text-sm text-muted">{m.desc}</p>
                    <p className="mt-1 text-sm font-semibold">{inr(m.price)}</p>
                  </div>
                  <QtyButton kind="item" id={m.id} />
                </article>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
