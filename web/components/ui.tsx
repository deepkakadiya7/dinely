"use client";

import { Minus, Plus } from "lucide-react";
import { useStore } from "./providers";
import { t } from "@/lib/i18n";
import type { CartLine } from "@/lib/orders";

/** Indian food-label mark: green square/dot = veg, red/brown triangle = non-veg. */
export function VegMark({ veg, size = 14 }: { veg: boolean; size?: number }) {
  const color = veg ? "#2f7d4a" : "#a0371f";
  return (
    <span
      aria-label={veg ? "Vegetarian" : "Non-vegetarian"}
      title={veg ? "Veg" : "Non-veg"}
      className="inline-flex shrink-0 items-center justify-center rounded-[3px] border-[1.5px] bg-white"
      style={{ width: size, height: size, borderColor: color }}
    >
      {veg ? (
        <span className="rounded-full" style={{ width: size * 0.45, height: size * 0.45, background: color }} />
      ) : (
        <span
          style={{
            width: 0,
            height: 0,
            borderLeft: `${size * 0.26}px solid transparent`,
            borderRight: `${size * 0.26}px solid transparent`,
            borderBottom: `${size * 0.45}px solid ${color}`,
          }}
        />
      )}
    </span>
  );
}

export function QtyButton({ kind, id, compact = false }: { kind: CartLine["kind"]; id: string; compact?: boolean }) {
  const { qtyOf, add, dec, lang } = useStore();
  const q = qtyOf(kind, id);
  const h = compact ? "h-8" : "h-9";
  if (q === 0) {
    return (
      <button
        onClick={() => add(kind, id)}
        className={`${h} rounded-lg border border-saffron bg-white px-4 text-sm font-semibold text-saffron-dark shadow-sm transition hover:bg-saffron hover:text-white`}
      >
        {t("add", lang)}
      </button>
    );
  }
  return (
    <div className={`${h} inline-flex items-center rounded-lg bg-saffron text-white shadow-sm`}>
      <button aria-label="Decrease" onClick={() => dec(kind, id)} className="px-2.5 hover:opacity-80">
        <Minus size={15} />
      </button>
      <span className="min-w-5 text-center text-sm font-semibold tabular-nums">{q}</span>
      <button aria-label="Increase" onClick={() => add(kind, id)} className="px-2.5 hover:opacity-80">
        <Plus size={15} />
      </button>
    </div>
  );
}
