"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Check } from "lucide-react";
import { Suspense, useEffect, useState } from "react";
import { inr, loadOrders, Order, ORDER_STAGES } from "@/lib/orders";

function OrderView() {
  const params = useSearchParams();
  const id = params.get("id") ?? "";
  const [order, setOrder] = useState<Order | null | undefined>(undefined);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    setOrder(loadOrders()[id] ?? null);
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [id]);

  if (order === undefined) return null;
  if (order === null) {
    return (
      <div className="mx-auto max-w-md px-4 py-24 text-center">
        <h1 className="font-display text-2xl font-bold">Order not found</h1>
        <p className="mt-2 text-muted">Orders are stored in this browser in demo mode.</p>
        <Link href="/demo" className="mt-6 inline-block font-semibold text-saffron-dark underline">Back to menu</Link>
      </div>
    );
  }

  // Demo: status advances on a timer. Phase 2 replaces this with live updates from the restaurant dashboard.
  const elapsed = (now - order.createdAt) / 1000;
  const current = ORDER_STAGES.reduce((acc, s, i) => (elapsed >= s.at ? i : acc), 0);

  return (
    <div className="mx-auto max-w-2xl px-4 py-12">
      <p className="text-sm text-muted">Order #{order.id}</p>
      <h1 className="font-display mt-1 text-3xl font-bold">Thank you, {order.customer.name}!</h1>
      <p className="mt-1 text-muted">
        {order.type === "delivery" ? "Delivery" : order.type === "takeaway" ? "Takeaway" : "Dine-in"} · {inr(order.bill.total)} ·{" "}
        {order.payment === "cod" ? "Cash" : "UPI"}
      </p>

      <ol className="mt-8 rounded-2xl border border-line bg-paper p-6">
        {ORDER_STAGES.map((s, i) => {
          const done = i <= current;
          return (
            <li key={s.key} className="relative flex gap-4 pb-6 last:pb-0">
              {i < ORDER_STAGES.length - 1 && (
                <span className={`absolute left-[13px] top-7 h-[calc(100%-20px)] w-0.5 ${i < current ? "bg-leaf" : "bg-line"}`} />
              )}
              <span
                className={`relative z-10 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 ${
                  done ? "border-leaf bg-leaf text-white" : "border-line bg-white"
                } ${i === current && i < ORDER_STAGES.length - 1 ? "ring-4 ring-leaf/20" : ""}`}
              >
                {done && <Check size={14} />}
              </span>
              <div className="pt-0.5">
                <p className={`font-medium ${done ? "" : "text-muted"}`}>{s.label}</p>
                {i === current && i < ORDER_STAGES.length - 1 && <p className="text-xs text-muted">In progress…</p>}
              </div>
            </li>
          );
        })}
      </ol>

      <div className="mt-6 rounded-2xl border border-line bg-paper p-6 text-sm">
        <ul className="divide-y divide-line">
          {order.lines.map((l) => (
            <li key={`${l.kind}-${l.id}`} className="flex justify-between py-2">
              <span>
                {l.name} <span className="text-muted">× {l.qty}</span>
              </span>
              <span className="tabular-nums">{inr(l.unitPrice * l.qty)}</span>
            </li>
          ))}
        </ul>
        <div className="mt-2 flex justify-between border-t border-line pt-3 font-bold">
          <span>{order.payment === "cod" ? "Total to pay" : "Total"}</span>
          <span>{inr(order.bill.total)}</span>
        </div>
      </div>

      <p className="mt-4 text-xs text-muted">Demo mode: status updates are simulated. In the live version, the kitchen updates them from the dashboard.</p>
      <Link href="/demo" className="mt-6 inline-block font-semibold text-saffron-dark underline">Order more</Link>
    </div>
  );
}

export default function OrderPage() {
  return (
    <Suspense fallback={null}>
      <OrderView />
    </Suspense>
  );
}
