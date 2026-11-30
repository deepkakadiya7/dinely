"use client";

import { Sparkles } from "lucide-react";
import { useStore } from "./providers";
import { QtyButton, VegMark } from "./ui";
import { t } from "@/lib/i18n";
import { inr } from "@/lib/orders";
import { SMART_COMBOS } from "@/lib/combos";

export function CombosSection() {
  const { lang } = useStore();
  return (
    <section id="combos" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-14">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-widest text-saffron-dark">
            <Sparkles size={14} /> AI-curated
          </p>
          <h2 className="font-display text-3xl font-bold">{t("combosTitle", lang)}</h2>
          <p className="mt-1 text-muted">{t("combosSub", lang)}</p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {SMART_COMBOS.map((c) => (
          <article key={c.id} className="flex flex-col rounded-2xl border border-line bg-paper p-5 shadow-sm">
            <div className="mb-4 flex h-24 items-center justify-center gap-2 rounded-xl bg-gradient-to-br from-saffron/15 to-chili/10 text-4xl">
              <span>{c.hero.emoji}</span>
              <span className="text-lg text-muted">+</span>
              <span>{c.boost.emoji}</span>
            </div>
            <div className="mb-1 flex items-center gap-1.5">
              <VegMark veg={c.hero.veg && c.boost.veg} size={12} />
              <span className="rounded bg-leaf/10 px-1.5 py-0.5 text-[11px] font-semibold text-leaf">
                {t("save", lang)} {inr(c.savings)}
              </span>
            </div>
            <h3 className="font-semibold leading-snug">
              {c.hero.name[lang]} <span className="text-muted">+</span> {c.boost.name[lang]}
            </h3>
            <div className="mt-auto flex items-center justify-between pt-4">
              <div>
                <span className="text-lg font-bold">{inr(c.price)}</span>
                <span className="ml-2 text-sm text-muted line-through">{inr(c.originalPrice)}</span>
              </div>
              <QtyButton kind="combo" id={c.id} />
            </div>
          </article>
        ))}
      </div>

      <p className="mt-4 text-xs text-muted">
        Demo note: combos are generated automatically. The engine pairs each bestseller with a slow-moving
        drink or dessert, so the restaurant moves more stock and raises average order value.
      </p>
    </section>
  );
}
