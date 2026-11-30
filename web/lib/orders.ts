import { COMBO_BY_ID } from "./combos";
import { MENU_BY_ID } from "./menu";
import { RESTAURANT } from "./restaurant";

export type CartLine = { kind: "item" | "combo"; id: string; qty: number };

export type OrderType = "delivery" | "takeaway" | "dine-in";

export type Order = {
  id: string;
  createdAt: number;
  customer: { name: string; phone: string; address?: string; note?: string };
  type: OrderType;
  payment: "cod" | "upi";
  source: "website" | "ai-call";
  lines: (CartLine & { name: string; unitPrice: number })[];
  bill: Bill;
};

export type Bill = { subtotal: number; gst: number; delivery: number; total: number };

export function lineInfo(line: CartLine) {
  if (line.kind === "combo") {
    const c = COMBO_BY_ID[line.id];
    if (!c) return null;
    return { name: `${c.hero.name.en} + ${c.boost.name.en}`, unitPrice: c.price, veg: c.hero.veg && c.boost.veg, emoji: `${c.hero.emoji}${c.boost.emoji}` };
  }
  const m = MENU_BY_ID[line.id];
  if (!m) return null;
  return { name: m.name.en, unitPrice: m.price, veg: m.veg, emoji: m.emoji };
}

export function computeBill(lines: CartLine[], type: OrderType = "delivery"): Bill {
  const subtotal = lines.reduce((s, l) => s + (lineInfo(l)?.unitPrice ?? 0) * l.qty, 0);
  const gst = Math.round(subtotal * RESTAURANT.gstRate);
  const delivery =
    type === "delivery" && subtotal > 0 && subtotal < RESTAURANT.freeDeliveryAbove ? RESTAURANT.deliveryFee : 0;
  return { subtotal, gst, delivery, total: subtotal + gst + delivery };
}

export const inr = (n: number) => `₹${n.toLocaleString("en-IN")}`;

// ---- Demo persistence (browser only). Phase 2 swaps this for Supabase. ----
const KEY = "restro-ai:orders";

export function saveOrder(o: Order) {
  const all = loadOrders();
  all[o.id] = o;
  localStorage.setItem(KEY, JSON.stringify(all));
}

export function loadOrders(): Record<string, Order> {
  try {
    return JSON.parse(localStorage.getItem(KEY) || "{}");
  } catch {
    return {};
  }
}

export const newOrderId = () => `SG${Date.now().toString().slice(-6)}`;

export const ORDER_STAGES = [
  { key: "placed", label: "Order placed", at: 0 },
  { key: "accepted", label: "Accepted by restaurant", at: 15 },
  { key: "preparing", label: "Being prepared", at: 45 },
  { key: "ready", label: "Ready / out for delivery", at: 120 },
  { key: "done", label: "Delivered / picked up", at: 240 },
] as const;
