// Base URL of the RestroAI backend (FastAPI on Render).
// Set NEXT_PUBLIC_API_URL in Vercel; falls back to the deployed instance.
export const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "https://restro-ai-api.onrender.com";

export type CreatedOrder = { code: string; subtotal: number; gst: number; delivery: number; total: number };

/** Persist an order to the backend so it appears on the restaurant dashboard. */
export async function createOrder(payload: {
  customer_name: string;
  customer_phone: string;
  address?: string;
  order_type: string;
  source: string;
  lang: string;
  lines: { kind: string; id: string; qty: number; boost?: string; price?: number }[];
}): Promise<CreatedOrder | null> {
  try {
    const res = await fetch(`${API_URL}/api/orders`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ restaurant: "spice-garden", ...payload }),
    });
    if (!res.ok) return null;
    return (await res.json()) as CreatedOrder;
  } catch {
    return null; // backend asleep/unreachable → demo still works locally
  }
}
