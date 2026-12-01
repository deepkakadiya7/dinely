"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useStore } from "@/components/providers";
import { VegMark } from "@/components/ui";
import { computeBill, inr, lineInfo, newOrderId, OrderType, saveOrder } from "@/lib/orders";
import { RESTAURANT } from "@/lib/restaurant";
import { createOrder } from "@/lib/api";

const TYPES: { id: OrderType; label: string }[] = [
  { id: "delivery", label: "Delivery" },
  { id: "takeaway", label: "Takeaway" },
  { id: "dine-in", label: "Dine-in" },
];

export default function CheckoutPage() {
  const { lines, clear } = useStore();
  const router = useRouter();
  const [type, setType] = useState<OrderType>("delivery");
  const [payment, setPayment] = useState<"cod" | "upi">("cod");
  const [placing, setPlacing] = useState(false);
  const bill = computeBill(lines, type);

  async function place(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!lines.length) return;
    setPlacing(true);
    const f = new FormData(e.currentTarget);
    const name = String(f.get("name"));
    const phone = String(f.get("phone"));
    const address = type === "delivery" ? String(f.get("address")) : undefined;
    const note = String(f.get("note") || "") || undefined;

    // Persist to the backend so the order lands on the restaurant dashboard.
    // Falls back to a local id if the backend is unreachable (demo stays working).
    const created = await createOrder({
      customer_name: name,
      customer_phone: phone,
      address,
      order_type: type,
      source: "website",
      lang: "en",
      lines: lines.map((l) => ({ kind: l.kind, id: l.id, qty: l.qty })),
    });
    const id = created?.code ?? newOrderId();

    saveOrder({
      id,
      createdAt: Date.now(),
      customer: { name, phone, address, note },
      type,
      payment,
      source: "website",
      lines: lines.map((l) => {
        const info = lineInfo(l)!;
        return { ...l, name: info.name, unitPrice: info.unitPrice };
      }),
      bill,
    });
    clear();
    router.push(`/order?id=${id}`);
  }

  if (!lines.length && !placing) {
    return (
      <div className="mx-auto max-w-md px-4 py-24 text-center">
        <p className="text-5xl">🛒</p>
        <h1 className="font-display mt-4 text-2xl font-bold">Your cart is empty</h1>
        <Link href="/#menu" className="mt-6 inline-block rounded-lg bg-saffron px-5 py-2.5 font-semibold text-white">
          Browse the menu
        </Link>
      </div>
    );
  }

  const input = "h-11 w-full rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-saffron";

  return (
    <div className="mx-auto max-w-5xl px-4 py-10">
      <h1 className="font-display text-3xl font-bold">Checkout</h1>
      <form onSubmit={place} className="mt-6 grid gap-8 lg:grid-cols-[1.3fr_1fr]">
        <div className="space-y-6">
          <fieldset className="rounded-2xl border border-line bg-paper p-5">
            <legend className="px-1 text-sm font-semibold">Order type</legend>
            <div className="grid grid-cols-3 gap-2">
              {TYPES.map((o) => (
                <button
                  type="button"
                  key={o.id}
                  onClick={() => setType(o.id)}
                  className={`h-11 rounded-lg border text-sm font-medium ${
                    type === o.id ? "border-saffron bg-saffron/10 text-saffron-dark" : "border-line bg-white text-muted"
                  }`}
                >
                  {o.label}
                </button>
              ))}
            </div>
          </fieldset>

          <fieldset className="grid gap-3 rounded-2xl border border-line bg-paper p-5 sm:grid-cols-2">
            <legend className="px-1 text-sm font-semibold">Your details</legend>
            <label className="text-sm">
              Name
              <input name="name" required className={`${input} mt-1`} />
            </label>
            <label className="text-sm">
              Mobile (for WhatsApp updates)
              <input name="phone" required inputMode="tel" pattern="[0-9+ ]{10,14}" className={`${input} mt-1`} />
            </label>
            {type === "delivery" && (
              <label className="text-sm sm:col-span-2">
                Delivery address
                <textarea name="address" required rows={2} className={`${input} mt-1 h-auto py-2`} placeholder="Flat, building, area — Surat" />
              </label>
            )}
            <label className="text-sm sm:col-span-2">
              Cooking note (optional)
              <input name="note" className={`${input} mt-1`} placeholder="e.g. less spicy, Jain, no onion-garlic" />
            </label>
          </fieldset>

          <fieldset className="rounded-2xl border border-line bg-paper p-5">
            <legend className="px-1 text-sm font-semibold">Payment</legend>
            <div className="grid grid-cols-2 gap-2">
              {(
                [
                  ["cod", type === "delivery" ? "Cash on delivery" : "Pay at counter"],
                  ["upi", "UPI (demo)"],
                ] as const
              ).map(([id, label]) => (
                <button
                  type="button"
                  key={id}
                  onClick={() => setPayment(id)}
                  className={`h-11 rounded-lg border text-sm font-medium ${
                    payment === id ? "border-saffron bg-saffron/10 text-saffron-dark" : "border-line bg-white text-muted"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
            <p className="mt-2 text-xs text-muted">Demo mode: no real payment is taken.</p>
          </fieldset>
        </div>

        <aside className="h-fit rounded-2xl border border-line bg-paper p-5 lg:sticky lg:top-24">
          <h2 className="font-semibold">Order summary · {RESTAURANT.name}</h2>
          <ul className="mt-3 divide-y divide-line text-sm">
            {lines.map((l) => {
              const info = lineInfo(l);
              if (!info) return null;
              return (
                <li key={`${l.kind}-${l.id}`} className="flex items-center gap-2 py-2">
                  <VegMark veg={info.veg} size={12} />
                  <span className="flex-1">
                    {info.name} <span className="text-muted">× {l.qty}</span>
                  </span>
                  <span className="tabular-nums">{inr(info.unitPrice * l.qty)}</span>
                </li>
              );
            })}
          </ul>
          <dl className="mt-3 space-y-1 border-t border-line pt-3 text-sm text-muted">
            <div className="flex justify-between"><dt>Subtotal</dt><dd>{inr(bill.subtotal)}</dd></div>
            <div className="flex justify-between"><dt>GST (5%)</dt><dd>{inr(bill.gst)}</dd></div>
            <div className="flex justify-between"><dt>Delivery</dt><dd>{bill.delivery ? inr(bill.delivery) : "FREE"}</dd></div>
            <div className="flex justify-between pt-2 text-base font-bold text-ink"><dt>Total</dt><dd>{inr(bill.total)}</dd></div>
          </dl>
          <button
            disabled={placing}
            className="mt-5 h-12 w-full rounded-lg bg-saffron font-semibold text-white hover:bg-saffron-dark disabled:opacity-60"
          >
            {placing ? "Placing…" : `Place order · ${inr(bill.total)}`}
          </button>
        </aside>
      </form>
    </div>
  );
}
