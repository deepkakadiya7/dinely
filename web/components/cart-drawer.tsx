"use client";

import Link from "next/link";
import { Sparkles, X } from "lucide-react";
import { useEffect } from "react";
import { useStore } from "./providers";
import { QtyButton, VegMark } from "./ui";
import { t } from "@/lib/i18n";
import { computeBill, inr, lineInfo } from "@/lib/orders";
import { COMBO_BY_ID, upsellSuggestions } from "@/lib/combos";

export function CartDrawer() {
  const { cartOpen, setCartOpen, lines, lang } = useStore();
  const bill = computeBill(lines);
  const inCart = new Set<string>();
  for (const l of lines) {
    if (l.kind === "item") inCart.add(l.id);
    else {
      const c = COMBO_BY_ID[l.id];
      if (c) [c.hero.id, c.boost.id].forEach((id) => inCart.add(id));
    }
  }
  const suggestions = upsellSuggestions(inCart);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setCartOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [setCartOpen]);

  return (
    <div className={`fixed inset-0 z-50 ${cartOpen ? "" : "pointer-events-none"}`} aria-hidden={!cartOpen}>
      <div
        onClick={() => setCartOpen(false)}
        className={`absolute inset-0 bg-ink/40 transition-opacity ${cartOpen ? "opacity-100" : "opacity-0"}`}
      />
      <aside
        className={`absolute right-0 top-0 flex h-full w-full max-w-md flex-col bg-paper shadow-2xl transition-transform duration-300 ${
          cartOpen ? "translate-x-0" : "invisible translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <h2 className="font-display text-xl font-semibold">{t("yourCart", lang)}</h2>
          <button aria-label="Close cart" onClick={() => setCartOpen(false)} className="rounded-md p-1.5 hover:bg-cream">
            <X size={20} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4">
          {lines.length === 0 ? (
            <p className="py-16 text-center text-muted">{t("emptyCart", lang)}</p>
          ) : (
            <ul className="divide-y divide-line">
              {lines.map((l) => {
                const info = lineInfo(l);
                if (!info) return null;
                return (
                  <li key={`${l.kind}-${l.id}`} className="flex items-center gap-3 py-3">
                    <span className="text-2xl">{info.emoji}</span>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5">
                        <VegMark veg={info.veg} size={12} />
                        <p className="truncate text-sm font-medium">{info.name}</p>
                      </div>
                      <p className="text-xs text-muted">
                        {l.kind === "combo" && <span className="mr-1 font-semibold text-saffron-dark">COMBO ·</span>}
                        {inr(info.unitPrice)}
                      </p>
                    </div>
                    <QtyButton kind={l.kind} id={l.id} compact />
                    <span className="w-14 text-right text-sm font-semibold tabular-nums">{inr(info.unitPrice * l.qty)}</span>
                  </li>
                );
              })}
            </ul>
          )}

          {lines.length > 0 && suggestions.length > 0 && (
            <div className="mt-5 rounded-xl border border-dashed border-saffron/50 bg-saffron/5 p-4">
              <p className="mb-3 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-saffron-dark">
                <Sparkles size={14} /> {t("pairsWell", lang)}
              </p>
              <ul className="space-y-2">
                {suggestions.map((s) => (
                  <li key={s.id} className="flex items-center gap-3">
                    <span className="text-xl">{s.emoji}</span>
                    <div className="flex-1">
                      <p className="text-sm font-medium">{s.name[lang]}</p>
                      <p className="text-xs text-muted">{inr(s.price)}</p>
                    </div>
                    <QtyButton kind="item" id={s.id} compact />
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {lines.length > 0 && (
          <div className="border-t border-line bg-cream/60 px-5 py-4">
            <dl className="space-y-1 text-sm">
              <Row label={t("subtotal", lang)} value={inr(bill.subtotal)} />
              <Row label={t("gst", lang)} value={inr(bill.gst)} />
              <Row label={t("delivery", lang)} value={bill.delivery ? inr(bill.delivery) : "FREE"} />
              <div className="flex justify-between pt-2 text-base font-bold">
                <dt>{t("total", lang)}</dt>
                <dd className="tabular-nums">{inr(bill.total)}</dd>
              </div>
            </dl>
            <Link
              href="/checkout"
              onClick={() => setCartOpen(false)}
              className="mt-4 flex h-11 items-center justify-center rounded-lg bg-saffron font-semibold text-white hover:bg-saffron-dark"
            >
              {t("checkout", lang)} · {inr(bill.total)}
            </Link>
          </div>
        )}
      </aside>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between text-muted">
      <dt>{label}</dt>
      <dd className="tabular-nums">{value}</dd>
    </div>
  );
}
