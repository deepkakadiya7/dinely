import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";
import { Header } from "@/components/header";
import { CartDrawer } from "@/components/cart-drawer";
import { RESTAURANT } from "@/lib/restaurant";

export const metadata: Metadata = {
  title: `${RESTAURANT.name}, ${RESTAURANT.city} · Order online or by AI call`,
  description: "Demo restaurant powered by RestroAI — multilingual AI ordering agent, smart combos and live dashboard.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <Providers>
          <Header />
          <main>{children}</main>
          <footer className="border-t border-line py-8 text-center text-xs text-muted">
            {RESTAURANT.name}, {RESTAURANT.city} · Demo restaurant ·{" "}
            <span className="font-semibold text-ink">Powered by RestroAI</span>
          </footer>
          <CartDrawer />
        </Providers>
      </body>
    </html>
  );
}
