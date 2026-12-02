"use client";

import { ArrowRight, Phone, Star } from "lucide-react";
import { useStore } from "@/components/providers";
import { CombosSection } from "@/components/combos-section";
import { MenuSection } from "@/components/menu-section";
import { AgentSection } from "@/components/agent-section";
import { ReserveSection } from "@/components/reserve-section";
import { t } from "@/lib/i18n";
import { RESTAURANT } from "@/lib/restaurant";

export default function Demo() {
  const { lang } = useStore();
  return (
    <>
      <div className="border-b border-line bg-ink/5 px-4 py-2 text-center text-xs text-muted">
        This is a live demo restaurant powered by RestroAI ·{" "}
        <a href="/" className="font-semibold text-saffron-dark hover:underline">
          ← Back to RestroAI
        </a>
      </div>
      <section className="relative overflow-hidden">
        <div className="pointer-events-none absolute -right-32 -top-32 h-96 w-96 rounded-full bg-saffron/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-40 left-1/3 h-80 w-80 rounded-full bg-chili/10 blur-3xl" />
        <div className="relative mx-auto grid max-w-6xl items-center gap-10 px-4 py-16 md:grid-cols-[1.3fr_1fr] md:py-24">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-saffron/40 bg-white/70 px-3 py-1 text-xs font-medium text-saffron-dark">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-saffron" /> {t("heroKicker", lang)}
            </span>
            <h1 className="font-display mt-5 text-4xl font-bold leading-[1.1] tracking-tight sm:text-5xl lg:text-6xl">
              {t("heroTitle", lang)}
            </h1>
            <p className="mt-5 max-w-xl text-lg text-muted">{t("heroSub", lang)}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <a
                href="#menu"
                className="inline-flex h-12 items-center gap-2 rounded-lg bg-saffron px-6 font-semibold text-white shadow-sm hover:bg-saffron-dark"
              >
                {t("orderNow", lang)} <ArrowRight size={18} />
              </a>
              <a
                href="#agent"
                className="inline-flex h-12 items-center gap-2 rounded-lg border border-ink/15 bg-white px-6 font-semibold hover:border-ink/40"
              >
                <Phone size={17} /> {t("talkToAi", lang)}
              </a>
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-muted">
              <span className="flex items-center gap-1">
                <Star size={15} className="fill-saffron text-saffron" /> 4.5 · demo rating
              </span>
              <span>{RESTAURANT.tagline[lang]}</span>
              <span>{RESTAURANT.hours}</span>
            </div>
          </div>

          <div className="relative mx-auto grid w-full max-w-sm grid-cols-2 gap-3">
            {[
              ["🍱", "Gujarati Thali", "₹299"],
              ["🍛", "Paneer Butter Masala", "₹269"],
              ["🍜", "Hakka Noodles", "₹189"],
              ["🍨", "Kesar Shrikhand", "₹119"],
            ].map(([e, n, p], i) => (
              <div
                key={n}
                className={`rounded-2xl border border-line bg-paper p-4 shadow-sm ${i % 2 ? "translate-y-6" : ""}`}
              >
                <div className="flex h-20 items-center justify-center rounded-xl bg-cream text-5xl">{e}</div>
                <p className="mt-3 text-sm font-semibold leading-tight">{n}</p>
                <p className="text-sm text-muted">{p}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <CombosSection />
      <MenuSection />
      <AgentSection />
      <ReserveSection />
    </>
  );
}
