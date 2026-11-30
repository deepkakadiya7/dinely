"use client";

import { Bot, CheckCircle2, Mic, Phone, User } from "lucide-react";
import { useEffect, useState } from "react";
import { useStore } from "./providers";
import { t } from "@/lib/i18n";
import type { Lang } from "@/lib/menu";
import { MENU_BY_ID } from "@/lib/menu";
import { SMART_COMBOS } from "@/lib/combos";
import { RESTAURANT } from "@/lib/restaurant";

// Sample call script built from live menu data, so prices always match the menu.
const combo = SMART_COMBOS.find((c) => c.hero.id === "paneer-butter-masala") ?? SMART_COMBOS[0];
const naan = MENU_BY_ID["butter-naan"];
const total = combo.price + naan.price * 4;

type Msg = { from: "ai" | "you"; text: string };

const SCRIPTS: Record<Lang, Msg[]> = {
  en: [
    { from: "ai", text: `Namaste! Welcome to ${RESTAURANT.name}. I'm Riya — what would you like to order?` },
    { from: "you", text: "One paneer butter masala and four butter naan, please." },
    { from: "ai", text: `Sure. We have a ${combo.hero.name.en} + ${combo.boost.name.en} combo for ₹${combo.price} — you save ₹${combo.savings}. Shall I add it?` },
    { from: "you", text: "Yes, add it." },
    { from: "ai", text: `Great! That's ₹${total} + GST. What's the delivery address?` },
    { from: "you", text: "Vesu, Surat." },
    { from: "ai", text: "Order confirmed! It'll reach you in about 35 minutes. I've sent the bill on WhatsApp." },
  ],
  hi: [
    { from: "ai", text: `नमस्ते! ${RESTAURANT.name} में आपका स्वागत है। मैं रिया हूँ — क्या ऑर्डर करेंगे?` },
    { from: "you", text: "एक पनीर बटर मसाला और चार बटर नान चाहिए।" },
    { from: "ai", text: `ज़रूर। ${combo.hero.name.hi} के साथ ${combo.boost.name.hi} का कॉम्बो ₹${combo.price} में है — ₹${combo.savings} की बचत। जोड़ दूँ?` },
    { from: "you", text: "हाँ, जोड़ दो।" },
    { from: "ai", text: `बढ़िया! कुल ₹${total} + GST। डिलीवरी का पता बताइए?` },
    { from: "you", text: "वेसू, सूरत।" },
    { from: "ai", text: "ऑर्डर कन्फर्म! लगभग 35 मिनट में पहुँच जाएगा। बिल WhatsApp पर भेज दिया है।" },
  ],
  gu: [
    { from: "ai", text: `નમસ્તે! ${RESTAURANT.name} માં આપનું સ્વાગત છે. હું રિયા — શું ઓર્ડર કરશો?` },
    { from: "you", text: "એક પનીર બટર મસાલા અને ચાર બટર નાન આપજો." },
    { from: "ai", text: `જરૂર. ${combo.hero.name.gu} સાથે ${combo.boost.name.gu} નો કોમ્બો ₹${combo.price} માં છે — ₹${combo.savings} ની બચત. ઉમેરું?` },
    { from: "you", text: "હા, ઉમેરી દો." },
    { from: "ai", text: `સરસ! કુલ ₹${total} + GST. ડિલિવરીનું સરનામું જણાવશો?` },
    { from: "you", text: "વેસુ, સુરત." },
    { from: "ai", text: "ઓર્ડર કન્ફર્મ! આશરે 35 મિનિટમાં પહોંચી જશે. બિલ WhatsApp પર મોકલી દીધું છે." },
  ],
};

const FEATURES = [
  "Gujarati · Hindi · English",
  "Takes the full order",
  "Suggests smart combos",
  "Sends order to kitchen live",
  "WhatsApp bill to customer",
  "Hands over to staff if needed",
];

export function AgentSection() {
  const { lang } = useStore();
  const script = SCRIPTS[lang];
  const [shown, setShown] = useState(1);

  useEffect(() => {
    setShown(1);
    const id = setInterval(() => setShown((s) => (s >= script.length ? s : s + 1)), 1600);
    return () => clearInterval(id);
  }, [lang, script.length]);

  return (
    <section id="agent" className="scroll-mt-16 bg-ink text-white">
      <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-16 lg:grid-cols-2">
        <div>
          <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-medium">
            <Mic size={13} /> AI Voice Agent
          </span>
          <h2 className="font-display mt-4 text-3xl font-bold leading-tight sm:text-4xl">{t("agentTitle", lang)}</h2>
          <p className="mt-3 max-w-lg text-white/70">{t("agentSub", lang)}</p>
          <ul className="mt-6 grid max-w-lg grid-cols-1 gap-2 sm:grid-cols-2">
            {FEATURES.map((f) => (
              <li key={f} className="flex items-center gap-2 text-sm text-white/85">
                <CheckCircle2 size={16} className="shrink-0 text-saffron" /> {f}
              </li>
            ))}
          </ul>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <button
              disabled
              className="inline-flex h-11 cursor-not-allowed items-center gap-2 rounded-lg bg-saffron px-5 font-semibold text-white opacity-80"
              title="Live voice demo ships in Phase 3"
            >
              <Phone size={17} /> {t("talkToAi", lang)}
            </button>
            <span className="text-xs text-white/50">Live voice call: coming in Phase 3. Below is a sample call.</span>
          </div>
        </div>

        <div className="rounded-3xl border border-white/10 bg-white/5 p-4 shadow-2xl">
          <div className="mb-3 flex items-center justify-between rounded-2xl bg-white/5 px-4 py-3">
            <div className="flex items-center gap-3">
              <span className="relative flex h-9 w-9 items-center justify-center rounded-full bg-saffron">
                <Bot size={18} />
                <span className="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-ink bg-green-400" />
              </span>
              <div>
                <p className="text-sm font-semibold">Riya · {RESTAURANT.name}</p>
                <p className="text-xs text-white/50">Incoming call · sample</p>
              </div>
            </div>
            <span className="rounded-md bg-white/10 px-2 py-0.5 text-[11px] uppercase tracking-wide text-white/60">{lang}</span>
          </div>
          <div className="flex min-h-80 flex-col gap-2.5 px-1 pb-1">
            {script.slice(0, shown).map((m, i) => (
              <div key={`${lang}-${i}`} className={`animate-fade-up flex items-end gap-2 ${m.from === "you" ? "flex-row-reverse" : ""}`}>
                <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${m.from === "ai" ? "bg-saffron" : "bg-white/20"}`}>
                  {m.from === "ai" ? <Bot size={13} /> : <User size={13} />}
                </span>
                <p
                  className={`max-w-[80%] rounded-2xl px-3.5 py-2 text-sm leading-relaxed ${
                    m.from === "ai" ? "rounded-bl-sm bg-white/10" : "rounded-br-sm bg-saffron text-white"
                  }`}
                >
                  {m.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
