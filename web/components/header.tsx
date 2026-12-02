"use client";

import Link from "next/link";
import { ShoppingBag } from "lucide-react";
import { useStore } from "./providers";
import { LANGS, t } from "@/lib/i18n";
import { RESTAURANT } from "@/lib/restaurant";

export function Header() {
  const { lang, setLang, count, setCartOpen } = useStore();
  return (
    <header className="sticky top-0 z-30 border-b border-line/80 bg-cream/90 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-4 px-4">
        <Link href="/demo" className="flex items-baseline gap-2">
          <span className="font-display text-xl font-bold tracking-tight">{RESTAURANT.name}</span>
          <span className="hidden text-xs text-muted sm:inline">{RESTAURANT.city}</span>
        </Link>

        <nav className="ml-6 hidden items-center gap-6 text-sm text-muted md:flex">
          <a href="/demo#combos" className="hover:text-ink">{t("navCombos", lang)}</a>
          <a href="/demo#menu" className="hover:text-ink">{t("navMenu", lang)}</a>
          <a href="/demo#agent" className="hover:text-ink">{t("navAgent", lang)}</a>
          <a href="/demo#reserve" className="hover:text-ink">{t("navReserve", lang)}</a>
        </nav>

        <div className="ml-auto flex items-center gap-3">
          <div className="flex rounded-lg border border-line bg-paper p-0.5 text-xs" role="group" aria-label="Language">
            {LANGS.map((l) => (
              <button
                key={l.id}
                onClick={() => setLang(l.id)}
                aria-pressed={lang === l.id}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  lang === l.id ? "bg-ink text-white" : "text-muted hover:text-ink"
                }`}
              >
                {l.label}
              </button>
            ))}
          </div>
          <button
            onClick={() => setCartOpen(true)}
            className="relative inline-flex h-9 items-center gap-2 rounded-lg bg-ink px-3 text-sm font-medium text-white hover:bg-ink/90"
          >
            <ShoppingBag size={16} />
            <span className="hidden sm:inline">{t("cart", lang)}</span>
            {count > 0 && (
              <span className="absolute -right-2 -top-2 flex h-5 min-w-5 items-center justify-center rounded-full bg-saffron px-1 text-[11px] font-bold">
                {count}
              </span>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
