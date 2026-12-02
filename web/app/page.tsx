import type { Metadata } from "next";
import {
  ArrowRight, Phone, MessageSquare, LayoutDashboard, Sparkles,
  Globe, Upload, Check, Mic, Languages, Store, TrendingUp,
} from "lucide-react";

export const metadata: Metadata = {
  title: "RestroAI — the AI ordering agent for Indian restaurants",
  description:
    "RestroAI gives your restaurant a multilingual AI agent (Gujarati, Hindi & English) that answers calls and chats, takes orders, upsells smart combos, and feeds a live owner dashboard. Works on your website or a hosted page.",
};

const FEATURES = [
  { icon: Phone, title: "AI calling & chat agent", body: "Riya greets every customer, understands the order, suggests add-ons and confirms it — by voice or chat, 24/7, with no hold music and no missed calls." },
  { icon: Languages, title: "Gujarati, Hindi & English", body: "Customers order the way they speak — mixed languages included. The agent understands “બે paneer tikka ane ek cold drink” and gets it right." },
  { icon: Sparkles, title: "Smart combo upsells", body: "The combo engine auto-pairs your slow movers with bestsellers at the right moment, lifting every order value without a pushy script." },
  { icon: LayoutDashboard, title: "Live owner dashboard", body: "Orders from the website, phone and AI land on one kitchen board in real time. Track revenue, top items, peak hours and AI call outcomes." },
  { icon: Globe, title: "Your site or a hosted page", body: "Have a website? Paste one line to embed the agent. No website? Get a ready-made ordering page in minutes — or we'll build you a full ordering website." },
  { icon: Upload, title: "Menu in 60 seconds", body: "Import your dishes by pasting a list, uploading a CSV, or snapping a photo of your printed menu — our AI reads it for you." },
];

const STEPS = [
  { n: "1", title: "Sign up", body: "Create your restaurant account — name, email, password. You get a tenant, a dashboard and an agent instantly." },
  { n: "2", title: "Add your menu", body: "Paste it, upload a CSV, or photograph your menu card. Prices and veg/non-veg are detected automatically." },
  { n: "3", title: "Go live", body: "Embed the agent on your site or share your hosted ordering page. Orders start flowing to your dashboard." },
];

const PLANS = [
  { id: "starter", name: "Starter", price: "₹999", tagline: "Get online and take orders", popular: false,
    features: ["AI chat agent (Guj/Hindi/English)", "Hosted ordering page", "Owner dashboard + live orders", "1 outlet"] },
  { id: "pro", name: "Pro", price: "₹2,499", tagline: "The full AI ordering stack", popular: true,
    features: ["Everything in Starter", "Voice agent", "Smart combos", "Menu import (CSV / paste / photo)", "Sales analytics", "Embeddable website widget"] },
  { id: "business", name: "Business", price: "₹4,999", tagline: "Scale across outlets", popular: false,
    features: ["Everything in Pro", "Live phone calls", "Up to 5 outlets", "Priority support", "Custom domain"] },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-cream text-ink">
      {/* Nav */}
      <header className="sticky top-0 z-30 border-b border-line/70 bg-cream/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-4 px-4">
          <a href="/" className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-saffron to-chili text-lg">⚡</span>
            <span className="font-display text-xl font-bold tracking-tight">RestroAI</span>
          </a>
          <nav className="ml-8 hidden items-center gap-6 text-sm text-muted md:flex">
            <a href="#features" className="hover:text-ink">Features</a>
            <a href="#how" className="hover:text-ink">How it works</a>
            <a href="#pricing" className="hover:text-ink">Pricing</a>
            <a href="/demo" className="hover:text-ink">Live demo</a>
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <a href="/login" className="font-medium text-muted hover:text-ink">Sign in</a>
            <a href="/login" className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-saffron px-4 font-semibold text-white hover:bg-saffron-dark">
              Start free <ArrowRight size={15} />
            </a>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="pointer-events-none absolute -right-40 -top-40 h-[28rem] w-[28rem] rounded-full bg-saffron/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-52 left-1/4 h-96 w-96 rounded-full bg-chili/10 blur-3xl" />
        <div className="relative mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 md:grid-cols-[1.25fr_1fr] md:py-24">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-saffron/40 bg-white/70 px-3 py-1 text-xs font-medium text-saffron-dark">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-saffron" /> AI ordering agent for Indian restaurants
            </span>
            <h1 className="font-display mt-5 text-4xl font-bold leading-[1.08] tracking-tight sm:text-5xl lg:text-6xl">
              Never miss an order. <span className="text-saffron-dark">Even when you&apos;re slammed.</span>
            </h1>
            <p className="mt-5 max-w-xl text-lg text-muted">
              RestroAI answers your calls and chats, takes the order in Gujarati, Hindi or English, upsells the right combo, and drops it straight onto your kitchen dashboard — all on autopilot.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <a href="/login" className="inline-flex h-12 items-center gap-2 rounded-lg bg-saffron px-6 font-semibold text-white shadow-sm hover:bg-saffron-dark">
                Start free <ArrowRight size={18} />
              </a>
              <a href="/demo" className="inline-flex h-12 items-center gap-2 rounded-lg border border-ink/15 bg-white px-6 font-semibold hover:border-ink/40">
                <Phone size={17} /> See the live demo
              </a>
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-muted">
              <span className="flex items-center gap-1.5"><Check size={15} className="text-saffron-dark" /> No website needed</span>
              <span className="flex items-center gap-1.5"><Check size={15} className="text-saffron-dark" /> Live in minutes</span>
              <span className="flex items-center gap-1.5"><Check size={15} className="text-saffron-dark" /> Made for Surat kitchens</span>
            </div>
          </div>

          {/* Chat mockup */}
          <div className="relative mx-auto w-full max-w-sm">
            <div className="rounded-3xl border border-line bg-paper p-4 shadow-xl">
              <div className="flex items-center gap-2 border-b border-line pb-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-saffron to-chili text-white"><Mic size={16} /></span>
                <div><p className="text-sm font-semibold leading-none">Riya · RestroAI</p><p className="mt-1 text-[11px] text-muted">Online · Gujarati</p></div>
                <span className="ml-auto h-2 w-2 animate-pulse rounded-full bg-green-500" />
              </div>
              <div className="space-y-3 py-4 text-sm">
                <div className="max-w-[85%] rounded-2xl rounded-bl-sm bg-cream px-3 py-2">Namaste! Shu order karu aaje? 😊</div>
                <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-sm bg-saffron px-3 py-2 text-white">બે paneer tikka ane ek cold drink</div>
                <div className="max-w-[90%] rounded-2xl rounded-bl-sm bg-cream px-3 py-2">
                  2× Paneer Tikka + 1 Cold Drink. Add garlic naan combo for <b>₹59</b> off? 🧄
                </div>
                <div className="ml-auto max-w-[70%] rounded-2xl rounded-br-sm bg-saffron px-3 py-2 text-white">Ha, add kari do</div>
                <div className="max-w-[90%] rounded-2xl rounded-bl-sm bg-cream px-3 py-2">Done! Total <b>₹565</b>. Order #RA204 is in the kitchen ✅</div>
              </div>
            </div>
            <div className="absolute -bottom-5 -left-5 hidden rounded-xl border border-line bg-white px-3 py-2 text-xs font-semibold shadow-lg sm:block">
              <span className="text-saffron-dark">+37%</span> avg order value
            </div>
          </div>
        </div>
      </section>

      {/* Stat strip */}
      <section className="border-y border-line bg-paper">
        <div className="mx-auto grid max-w-6xl grid-cols-2 gap-6 px-4 py-8 text-center md:grid-cols-4">
          {[["24/7", "Agent never sleeps"], ["3", "Languages understood"], ["<60s", "To import a menu"], ["1 line", "To embed anywhere"]].map(([a, b]) => (
            <div key={b}>
              <p className="font-display text-3xl font-bold text-saffron-dark">{a}</p>
              <p className="mt-1 text-sm text-muted">{b}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-6xl px-4 py-20">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="font-display text-3xl font-bold tracking-tight sm:text-4xl">Everything a busy kitchen needs</h2>
          <p className="mt-3 text-muted">One platform that answers, understands, upsells and tracks — so your staff can cook, not juggle the phone.</p>
        </div>
        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <div key={f.title} className="rounded-2xl border border-line bg-paper p-6 shadow-sm transition hover:shadow-md">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-saffron/15 text-saffron-dark"><f.icon size={20} /></span>
              <h3 className="mt-4 font-semibold">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{f.body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="border-y border-line bg-paper">
        <div className="mx-auto max-w-6xl px-4 py-20">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="font-display text-3xl font-bold tracking-tight sm:text-4xl">Live in three steps</h2>
            <p className="mt-3 text-muted">No installs, no integrations, no developer. If you can post a photo, you can set up RestroAI.</p>
          </div>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {STEPS.map((s) => (
              <div key={s.n} className="relative rounded-2xl border border-line bg-cream p-6">
                <span className="flex h-10 w-10 items-center justify-center rounded-full bg-saffron font-display text-lg font-bold text-white">{s.n}</span>
                <h3 className="mt-4 font-semibold">{s.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{s.body}</p>
              </div>
            ))}
          </div>
          <div className="mt-10 text-center">
            <a href="/demo" className="inline-flex items-center gap-2 font-semibold text-saffron-dark hover:underline">
              <Store size={17} /> Try the live demo restaurant <ArrowRight size={16} />
            </a>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="mx-auto max-w-6xl px-4 py-20">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="font-display text-3xl font-bold tracking-tight sm:text-4xl">Simple pricing</h2>
          <p className="mt-3 text-muted">Start free, upgrade when the orders roll in. Cancel anytime.</p>
        </div>
        <div className="mt-12 grid gap-6 md:grid-cols-3">
          {PLANS.map((p) => (
            <div key={p.id} className={`relative flex flex-col rounded-2xl border bg-paper p-6 ${p.popular ? "border-saffron shadow-lg" : "border-line shadow-sm"}`}>
              {p.popular && <span className="absolute -top-3 right-6 rounded-full bg-saffron px-3 py-1 text-[11px] font-bold text-white">POPULAR</span>}
              <h3 className="font-display text-xl font-bold">{p.name}</h3>
              <p className="mt-1 text-sm text-muted">{p.tagline}</p>
              <p className="mt-4 font-display text-4xl font-bold">{p.price}<span className="text-base font-medium text-muted">/mo</span></p>
              <ul className="mt-5 flex-1 space-y-2 text-sm">
                {p.features.map((f) => (
                  <li key={f} className="flex items-start gap-2"><Check size={16} className="mt-0.5 shrink-0 text-saffron-dark" />{f}</li>
                ))}
              </ul>
              <a href="/login" className={`mt-6 inline-flex h-11 items-center justify-center rounded-lg px-4 font-semibold ${p.popular ? "bg-saffron text-white hover:bg-saffron-dark" : "border border-line bg-white hover:border-ink/40"}`}>
                Choose {p.name}
              </a>
            </div>
          ))}
        </div>
      </section>

      {/* CTA band */}
      <section className="relative overflow-hidden bg-ink text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full bg-saffron/30 blur-3xl" />
        <div className="relative mx-auto max-w-4xl px-4 py-16 text-center">
          <TrendingUp className="mx-auto text-saffron" size={32} />
          <h2 className="font-display mt-4 text-3xl font-bold tracking-tight sm:text-4xl">Give your restaurant an AI that never misses an order</h2>
          <p className="mx-auto mt-3 max-w-xl text-white/70">Set it up tonight. Take orders in three languages tomorrow.</p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <a href="/login" className="inline-flex h-12 items-center gap-2 rounded-lg bg-saffron px-7 font-semibold text-white hover:bg-saffron-dark">
              Start free <ArrowRight size={18} />
            </a>
            <a href="/demo" className="inline-flex h-12 items-center gap-2 rounded-lg border border-white/25 px-7 font-semibold hover:border-white/60">
              <MessageSquare size={17} /> See it in action
            </a>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-line bg-cream">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-4 py-8 text-sm text-muted sm:flex-row">
          <span className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-gradient-to-br from-saffron to-chili text-sm">⚡</span>
            <span className="font-display font-bold text-ink">RestroAI</span> · Surat, Gujarat
          </span>
          <div className="flex flex-wrap items-center gap-5">
            <a href="/demo" className="hover:text-ink">Live demo</a>
            <a href="mailto:deepkakadiya0000@gmail.com?subject=RestroAI%20%E2%80%94%20build%20my%20restaurant%20website" className="hover:text-ink">Build my website</a>
            <a href="/login" className="hover:text-ink">Sign in</a>
            <a href="/login" className="font-semibold text-saffron-dark hover:underline">Start free</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
