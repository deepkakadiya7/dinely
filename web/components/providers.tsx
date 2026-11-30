"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { Lang } from "@/lib/menu";
import type { CartLine } from "@/lib/orders";

type Store = {
  lang: Lang;
  setLang: (l: Lang) => void;
  lines: CartLine[];
  add: (kind: CartLine["kind"], id: string) => void;
  dec: (kind: CartLine["kind"], id: string) => void;
  qtyOf: (kind: CartLine["kind"], id: string) => number;
  clear: () => void;
  count: number;
  cartOpen: boolean;
  setCartOpen: (o: boolean) => void;
};

const Ctx = createContext<Store | null>(null);
const CART_KEY = "restro-ai:cart";
const LANG_KEY = "restro-ai:lang";

export function Providers({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  const [lines, setLines] = useState<CartLine[]>([]);
  const [cartOpen, setCartOpen] = useState(false);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    try {
      const l = localStorage.getItem(LANG_KEY) as Lang | null;
      if (l === "en" || l === "hi" || l === "gu") setLangState(l);
      const stored: CartLine[] = JSON.parse(localStorage.getItem(CART_KEY) || "[]");
      // Don't wipe anything added before hydration finished.
      setLines((prev) => (prev.length ? prev : stored));
    } catch {}
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem(CART_KEY, JSON.stringify(lines));
    } catch {}
  }, [lines, hydrated]);

  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    try {
      localStorage.setItem(LANG_KEY, l);
    } catch {}
  }, []);

  const add = useCallback((kind: CartLine["kind"], id: string) => {
    setLines((prev) => {
      const i = prev.findIndex((l) => l.kind === kind && l.id === id);
      if (i === -1) return [...prev, { kind, id, qty: 1 }];
      const next = [...prev];
      next[i] = { ...next[i], qty: next[i].qty + 1 };
      return next;
    });
  }, []);

  const dec = useCallback((kind: CartLine["kind"], id: string) => {
    setLines((prev) =>
      prev
        .map((l) => (l.kind === kind && l.id === id ? { ...l, qty: l.qty - 1 } : l))
        .filter((l) => l.qty > 0),
    );
  }, []);

  const qtyOf = useCallback(
    (kind: CartLine["kind"], id: string) => lines.find((l) => l.kind === kind && l.id === id)?.qty ?? 0,
    [lines],
  );

  const value = useMemo<Store>(
    () => ({
      lang,
      setLang,
      lines,
      add,
      dec,
      qtyOf,
      clear: () => setLines([]),
      count: lines.reduce((s, l) => s + l.qty, 0),
      cartOpen,
      setCartOpen,
    }),
    [lang, setLang, lines, add, dec, qtyOf, cartOpen],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error("useStore must be used inside <Providers>");
  return s;
}
