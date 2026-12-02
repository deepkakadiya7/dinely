import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";
import { ShopHeader, ShopFooter, ShopCart } from "@/components/shop-chrome";

export const metadata: Metadata = {
  title: "RestroAI — AI ordering agent for restaurants",
  description:
    "RestroAI gives restaurants a multilingual AI agent (Gujarati, Hindi & English) that takes orders by voice or chat, upsells smart combos, and feeds a live owner dashboard.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <Providers>
          <ShopHeader />
          <main>{children}</main>
          <ShopFooter />
          <ShopCart />
        </Providers>
      </body>
    </html>
  );
}
