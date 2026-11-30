export type Lang = "en" | "hi" | "gu";
export type L10n = Record<Lang, string>;

export type CategoryId =
  | "starters"
  | "gujarati"
  | "punjabi"
  | "breads"
  | "chinese"
  | "beverages"
  | "desserts";

export type MenuItem = {
  id: string;
  name: L10n;
  desc: string;
  price: number;
  veg: boolean;
  category: CategoryId;
  emoji: string;
  /** Units sold in the last 30 days. Drives bestseller badges and the combo engine. */
  sold30d: number;
  spicy?: boolean;
  jain?: boolean;
};

export const CATEGORIES: { id: CategoryId; name: L10n }[] = [
  { id: "starters", name: { en: "Starters", hi: "स्टार्टर्स", gu: "સ્ટાર્ટર્સ" } },
  { id: "gujarati", name: { en: "Gujarati", hi: "गुजराती", gu: "ગુજરાતી" } },
  { id: "punjabi", name: { en: "Punjabi", hi: "पंजाबी", gu: "પંજાબી" } },
  { id: "breads", name: { en: "Breads & Rice", hi: "रोटी और चावल", gu: "રોટી અને ભાત" } },
  { id: "chinese", name: { en: "Chinese", hi: "चाइनीज़", gu: "ચાઇનીઝ" } },
  { id: "beverages", name: { en: "Beverages", hi: "पेय", gu: "પીણાં" } },
  { id: "desserts", name: { en: "Desserts", hi: "मिठाई", gu: "મીઠાઈ" } },
];

export const MENU: MenuItem[] = [
  // Starters
  { id: "paneer-tikka", name: { en: "Paneer Tikka", hi: "पनीर टिक्का", gu: "પનીર ટિક્કા" }, desc: "Tandoor-grilled cottage cheese, mint chutney", price: 249, veg: true, category: "starters", emoji: "🧀", sold30d: 420 },
  { id: "hara-bhara-kabab", name: { en: "Hara Bhara Kabab", hi: "हरा भरा कबाब", gu: "હરા ભરા કબાબ" }, desc: "Spinach & green pea patties", price: 199, veg: true, category: "starters", emoji: "🥬", sold30d: 95 },
  { id: "crispy-corn", name: { en: "Crispy Corn", hi: "क्रिस्पी कॉर्न", gu: "ક્રિસ્પી કોર્ન" }, desc: "Golden fried corn, pepper & spices", price: 179, veg: true, category: "starters", emoji: "🌽", sold30d: 150, jain: true },
  { id: "chicken-tikka", name: { en: "Chicken Tikka", hi: "चिकन टिक्का", gu: "ચિકન ટિક્કા" }, desc: "Smoky tandoori chicken, 6 pcs", price: 299, veg: false, category: "starters", emoji: "🍗", sold30d: 380, spicy: true },

  // Gujarati
  { id: "gujarati-thali", name: { en: "Gujarati Thali", hi: "गुजराती थाली", gu: "ગુજરાતી થાળી" }, desc: "2 sabzi, dal, kadhi, rice, rotli, farsan, sweet", price: 299, veg: true, category: "gujarati", emoji: "🍱", sold30d: 510 },
  { id: "khaman", name: { en: "Khaman Dhokla", hi: "खमन ढोकला", gu: "ખમણ ઢોકળા" }, desc: "Soft steamed gram-flour cake, tempered", price: 99, veg: true, category: "gujarati", emoji: "🟨", sold30d: 260, jain: true },
  { id: "undhiyu", name: { en: "Undhiyu", hi: "उंधियू", gu: "ઊંધિયું" }, desc: "Surti winter special mixed-veg curry", price: 229, veg: true, category: "gujarati", emoji: "🥘", sold30d: 140 },
  { id: "sev-tameta", name: { en: "Sev Tameta", hi: "सेव टमाटर", gu: "સેવ ટામેટા" }, desc: "Tangy tomato curry topped with sev", price: 169, veg: true, category: "gujarati", emoji: "🍅", sold30d: 70 },

  // Punjabi
  { id: "paneer-butter-masala", name: { en: "Paneer Butter Masala", hi: "पनीर बटर मसाला", gu: "પનીર બટર મસાલા" }, desc: "Paneer in rich tomato-butter gravy", price: 269, veg: true, category: "punjabi", emoji: "🍛", sold30d: 600 },
  { id: "dal-makhani", name: { en: "Dal Makhani", hi: "दाल मखनी", gu: "દાલ મખની" }, desc: "Slow-cooked black lentils, cream", price: 219, veg: true, category: "punjabi", emoji: "🍲", sold30d: 330 },
  { id: "veg-kolhapuri", name: { en: "Veg Kolhapuri", hi: "वेज कोल्हापुरी", gu: "વેજ કોલ્હાપુરી" }, desc: "Mixed vegetables, fiery Kolhapuri masala", price: 229, veg: true, category: "punjabi", emoji: "🌶️", sold30d: 60, spicy: true },
  { id: "butter-chicken", name: { en: "Butter Chicken", hi: "बटर चिकन", gu: "બટર ચિકન" }, desc: "Tandoori chicken in makhani gravy", price: 329, veg: false, category: "punjabi", emoji: "🥘", sold30d: 450 },

  // Breads & rice
  { id: "butter-naan", name: { en: "Butter Naan", hi: "बटर नान", gu: "બટર નાન" }, desc: "Tandoor naan brushed with butter", price: 49, veg: true, category: "breads", emoji: "🫓", sold30d: 900 },
  { id: "jeera-rice", name: { en: "Jeera Rice", hi: "जीरा राइस", gu: "જીરા રાઈસ" }, desc: "Basmati tempered with cumin", price: 149, veg: true, category: "breads", emoji: "🍚", sold30d: 210 },

  // Chinese
  { id: "hakka-noodles", name: { en: "Veg Hakka Noodles", hi: "वेज हक्का नूडल्स", gu: "વેજ હક્કા નૂડલ્સ" }, desc: "Wok-tossed noodles, crunchy veggies", price: 189, veg: true, category: "chinese", emoji: "🍜", sold30d: 400 },
  { id: "veg-manchurian", name: { en: "Veg Manchurian", hi: "वेज मंचूरियन", gu: "વેજ મન્ચુરિયન" }, desc: "Veg balls in soy-garlic gravy", price: 199, veg: true, category: "chinese", emoji: "🥟", sold30d: 310 },
  { id: "schezwan-rice", name: { en: "Schezwan Fried Rice", hi: "शेज़वान फ्राइड राइस", gu: "શેઝવાન ફ્રાઇડ રાઈસ" }, desc: "Spicy schezwan sauce, wok-fried rice", price: 199, veg: true, category: "chinese", emoji: "🍚", sold30d: 120, spicy: true },
  { id: "chilli-chicken", name: { en: "Chilli Chicken", hi: "चिली चिकन", gu: "ચિલી ચિકન" }, desc: "Indo-Chinese chicken, peppers & onion", price: 279, veg: false, category: "chinese", emoji: "🍗", sold30d: 90, spicy: true },

  // Beverages
  { id: "masala-chaas", name: { en: "Masala Chaas", hi: "मसाला छाछ", gu: "મસાલા છાશ" }, desc: "Spiced buttermilk", price: 49, veg: true, category: "beverages", emoji: "🥛", sold30d: 350, jain: true },
  { id: "sweet-lassi", name: { en: "Sweet Lassi", hi: "मीठी लस्सी", gu: "મીઠી લસ્સી" }, desc: "Thick Punjabi-style yogurt drink", price: 89, veg: true, category: "beverages", emoji: "🥤", sold30d: 140 },
  { id: "lime-soda", name: { en: "Fresh Lime Soda", hi: "फ्रेश लाइम सोडा", gu: "ફ્રેશ લાઇમ સોડા" }, desc: "Sweet, salted or mixed", price: 79, veg: true, category: "beverages", emoji: "🍋", sold30d: 65, jain: true },
  { id: "masala-chai", name: { en: "Masala Chai", hi: "मसाला चाय", gu: "મસાલા ચા" }, desc: "Kadak chai with ginger & elaichi", price: 39, veg: true, category: "beverages", emoji: "☕", sold30d: 180 },

  // Desserts
  { id: "gulab-jamun", name: { en: "Gulab Jamun", hi: "गुलाब जामुन", gu: "ગુલાબ જાંબુ" }, desc: "2 pcs, warm, in rose syrup", price: 89, veg: true, category: "desserts", emoji: "🍡", sold30d: 230 },
  { id: "kesar-shrikhand", name: { en: "Kesar Shrikhand", hi: "केसर श्रीखंड", gu: "કેસર શ્રીખંડ" }, desc: "Saffron hung-curd dessert", price: 119, veg: true, category: "desserts", emoji: "🍨", sold30d: 45, jain: true },
  { id: "malai-kulfi", name: { en: "Malai Kulfi", hi: "मलाई कुल्फी", gu: "મલાઈ કુલ્ફી" }, desc: "Traditional frozen milk dessert", price: 99, veg: true, category: "desserts", emoji: "🍦", sold30d: 75 },
];

export const MENU_BY_ID: Record<string, MenuItem> = Object.fromEntries(MENU.map((m) => [m.id, m]));

const sortedSales = [...MENU].map((m) => m.sold30d).sort((a, b) => b - a);
/** Top ~20% by sales get the "Bestseller" badge. */
export const BESTSELLER_MIN = sortedSales[Math.floor(sortedSales.length * 0.2)];
export const isBestseller = (m: MenuItem) => m.sold30d >= BESTSELLER_MIN;
