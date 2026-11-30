import { CategoryId, MENU, MenuItem } from "./menu";

/**
 * Smart Combo Engine (v1, rule-based).
 *
 * Idea: pair each HIGH-selling main with a LOW-selling complementary item
 * (drink / dessert) at a discount. The bestseller pulls the slow item along,
 * so the restaurant clears slow stock and raises average order value.
 *
 * Phase 2 replaces the static sales numbers with live order data from the
 * database and adds association-rule mining (Apriori) on real baskets.
 */

export type Combo = {
  id: string;
  hero: MenuItem; // high seller
  boost: MenuItem; // low seller being pushed
  originalPrice: number;
  price: number;
  savings: number;
};

const MAIN_CATEGORIES: CategoryId[] = ["starters", "gujarati", "punjabi", "chinese"];

const COMPLEMENTS: Partial<Record<CategoryId, CategoryId[]>> = {
  starters: ["beverages", "desserts"],
  gujarati: ["desserts"],
  punjabi: ["beverages"],
  chinese: ["beverages", "desserts"],
};

const DISCOUNT = 0.15;
const MAX_COMBOS = 4;

const median = (nums: number[]) => {
  const s = [...nums].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
};

/** Round down to a "menu-friendly" price ending in 9 (e.g. 327 -> 319, 330 -> 329). */
const menuPrice = (n: number) => {
  const p = Math.floor((n + 1) / 10) * 10 - 1;
  return p > 0 ? p : Math.round(n);
};

export function buildSmartCombos(menu: MenuItem[] = MENU): Combo[] {
  const med = median(menu.map((m) => m.sold30d));
  const highs = menu
    .filter((m) => MAIN_CATEGORIES.includes(m.category) && m.sold30d > med)
    .sort((a, b) => b.sold30d - a.sold30d);
  const lows = menu.filter((m) => m.sold30d < med);

  const used = new Set<string>();
  const combos: Combo[] = [];

  for (const hero of highs) {
    if (combos.length >= MAX_COMBOS) break;
    const cats = COMPLEMENTS[hero.category] ?? [];
    const boost = lows
      .filter((l) => cats.includes(l.category) && !used.has(l.id))
      .filter((l) => hero.veg === false || l.veg) // never add non-veg to a veg dish
      .sort((a, b) => a.sold30d - b.sold30d)[0];
    if (!boost) continue;

    used.add(boost.id);
    const originalPrice = hero.price + boost.price;
    const price = menuPrice(originalPrice * (1 - DISCOUNT));
    combos.push({
      id: `combo-${hero.id}-${boost.id}`,
      hero,
      boost,
      originalPrice,
      price,
      savings: originalPrice - price,
    });
  }
  return combos;
}

export const SMART_COMBOS = buildSmartCombos();
export const COMBO_BY_ID: Record<string, Combo> = Object.fromEntries(SMART_COMBOS.map((c) => [c.id, c]));

/** Cart upsell: slowest-selling drinks/desserts not already in the cart. */
export function upsellSuggestions(inCart: Set<string>, limit = 2): MenuItem[] {
  return MENU.filter((m) => (m.category === "beverages" || m.category === "desserts") && !inCart.has(m.id))
    .sort((a, b) => a.sold30d - b.sold30d)
    .slice(0, limit);
}
