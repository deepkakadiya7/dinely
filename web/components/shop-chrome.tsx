"use client";

import { usePathname } from "next/navigation";
import { Header } from "./header";
import { CartDrawer } from "./cart-drawer";
import { RESTAURANT } from "@/lib/restaurant";

// The restaurant chrome (header, cart, footer) shows on the demo/shop routes,
// but NOT on the RestroAI marketing landing page at "/".
function isShop(path: string | null) {
  return path !== "/";
}

export function ShopHeader() {
  return isShop(usePathname()) ? <Header /> : null;
}

export function ShopCart() {
  return isShop(usePathname()) ? <CartDrawer /> : null;
}

export function ShopFooter() {
  if (!isShop(usePathname())) return null;
  return (
    <footer className="border-t border-line py-8 text-center text-xs text-muted">
      {RESTAURANT.name}, {RESTAURANT.city} · Demo restaurant ·{" "}
      <span className="font-semibold text-ink">Powered by RestroAI</span>
    </footer>
  );
}
