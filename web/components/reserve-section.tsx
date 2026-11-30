"use client";

import { CalendarCheck, Clock, MapPin, Phone } from "lucide-react";
import { useState } from "react";
import { useStore } from "./providers";
import { t } from "@/lib/i18n";
import { RESTAURANT } from "@/lib/restaurant";

export function ReserveSection() {
  const { lang } = useStore();
  const [done, setDone] = useState<null | { name: string; date: string; time: string; guests: string }>(null);

  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const r = {
      name: String(f.get("name")),
      phone: String(f.get("phone")),
      date: String(f.get("date")),
      time: String(f.get("time")),
      guests: String(f.get("guests")),
      createdAt: Date.now(),
    };
    try {
      const all = JSON.parse(localStorage.getItem("restro-ai:reservations") || "[]");
      localStorage.setItem("restro-ai:reservations", JSON.stringify([...all, r]));
    } catch {}
    setDone(r);
  }

  const input = "h-10 w-full rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-saffron";

  return (
    <section id="reserve" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-14">
      <div className="grid gap-10 lg:grid-cols-[1fr_1.2fr]">
        <div>
          <h2 className="font-display text-3xl font-bold">{t("reserveTitle", lang)}</h2>
          <p className="mt-1 text-muted">{t("reserveSub", lang)}</p>
          <ul className="mt-6 space-y-3 text-sm">
            <li className="flex gap-3"><MapPin size={18} className="shrink-0 text-saffron" /> {RESTAURANT.address}</li>
            <li className="flex gap-3"><Clock size={18} className="shrink-0 text-saffron" /> {RESTAURANT.hours} · all days</li>
            <li className="flex gap-3"><Phone size={18} className="shrink-0 text-saffron" /> {RESTAURANT.phone} (demo)</li>
          </ul>
        </div>

        {done ? (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-line bg-paper p-8 text-center">
            <CalendarCheck size={40} className="text-leaf" />
            <p className="mt-3 text-lg font-semibold">Table requested, {done.name}!</p>
            <p className="mt-1 text-sm text-muted">
              {done.guests} guests · {done.date} at {done.time}. The restaurant will confirm on WhatsApp.
            </p>
            <button onClick={() => setDone(null)} className="mt-5 text-sm font-medium text-saffron-dark underline">
              Book another
            </button>
          </div>
        ) : (
          <form onSubmit={submit} className="grid gap-3 rounded-2xl border border-line bg-paper p-6 sm:grid-cols-2">
            <label className="text-sm">
              Name
              <input name="name" required className={`${input} mt-1`} />
            </label>
            <label className="text-sm">
              Mobile
              <input name="phone" required inputMode="tel" pattern="[0-9+ ]{10,14}" className={`${input} mt-1`} />
            </label>
            <label className="text-sm">
              Date
              <input name="date" type="date" required className={`${input} mt-1`} />
            </label>
            <label className="text-sm">
              Time
              <input name="time" type="time" required min="11:00" max="22:30" className={`${input} mt-1`} />
            </label>
            <label className="text-sm sm:col-span-2">
              Guests
              <select name="guests" className={`${input} mt-1`} defaultValue="2">
                {[1, 2, 3, 4, 5, 6, 8, 10, 12].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
            <button className="h-11 rounded-lg bg-ink font-semibold text-white hover:bg-ink/90 sm:col-span-2">
              {t("reserveTitle", lang)}
            </button>
          </form>
        )}
      </div>
    </section>
  );
}
