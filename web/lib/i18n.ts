import type { Lang } from "./menu";

const dict = {
  navMenu: { en: "Menu", hi: "मेन्यू", gu: "મેનુ" },
  navCombos: { en: "Combos", hi: "कॉम्बो", gu: "કોમ્બો" },
  navAgent: { en: "AI Ordering", hi: "AI ऑर्डर", gu: "AI ઓર્ડર" },
  navReserve: { en: "Reserve", hi: "टेबल बुक", gu: "ટેબલ બુક" },
  cart: { en: "Cart", hi: "कार्ट", gu: "કાર્ટ" },
  heroKicker: { en: "Now taking orders by AI call", hi: "अब AI कॉल से ऑर्डर करें", gu: "હવે AI કોલથી ઓર્ડર કરો" },
  heroTitle: { en: "Surat's favourite flavours, one call away.", hi: "सूरत का पसंदीदा स्वाद, बस एक कॉल दूर।", gu: "સુરતનો મનપસંદ સ્વાદ, બસ એક કોલ દૂર." },
  heroSub: {
    en: "Order online or just call — our AI assistant takes your order in Gujarati, Hindi or English.",
    hi: "ऑनलाइन ऑर्डर करें या बस कॉल करें — हमारा AI असिस्टेंट गुजराती, हिंदी या अंग्रेज़ी में ऑर्डर लेता है।",
    gu: "ઓનલાઇન ઓર્ડર કરો અથવા ફક્ત કોલ કરો — અમારો AI આસિસ્ટન્ટ ગુજરાતી, હિન્દી કે અંગ્રેજીમાં ઓર્ડર લે છે.",
  },
  orderNow: { en: "Order now", hi: "अभी ऑर्डर करें", gu: "હમણાં ઓર્ડર કરો" },
  talkToAi: { en: "Talk to AI", hi: "AI से बात करें", gu: "AI સાથે વાત કરો" },
  combosTitle: { en: "Smart Combos", hi: "स्मार्ट कॉम्बो", gu: "સ્માર્ટ કોમ્બો" },
  combosSub: { en: "Hand-picked pairings at a better price.", hi: "बेहतरीन जोड़ी, बेहतर दाम में।", gu: "શ્રેષ્ઠ જોડી, વધુ સારા ભાવે." },
  save: { en: "Save", hi: "बचत", gu: "બચત" },
  add: { en: "Add", hi: "जोड़ें", gu: "ઉમેરો" },
  menuTitle: { en: "Our Menu", hi: "हमारा मेन्यू", gu: "અમારું મેનુ" },
  search: { en: "Search dishes…", hi: "डिश खोजें…", gu: "વાનગી શોધો…" },
  vegOnly: { en: "Veg only", hi: "सिर्फ़ वेज", gu: "ફક્ત વેજ" },
  all: { en: "All", hi: "सभी", gu: "બધું" },
  bestseller: { en: "Bestseller", hi: "बेस्टसेलर", gu: "બેસ્ટસેલર" },
  spicy: { en: "Spicy", hi: "तीखा", gu: "તીખું" },
  jain: { en: "Jain option", hi: "जैन विकल्प", gu: "જૈન વિકલ્પ" },
  noResults: { en: "No dishes match your search.", hi: "कोई डिश नहीं मिली।", gu: "કોઈ વાનગી મળી નથી." },
  yourCart: { en: "Your order", hi: "आपका ऑर्डर", gu: "તમારો ઓર્ડર" },
  emptyCart: { en: "Your cart is empty. Add something tasty!", hi: "कार्ट खाली है। कुछ स्वादिष्ट जोड़ें!", gu: "કાર્ટ ખાલી છે. કંઈક સ્વાદિષ્ટ ઉમેરો!" },
  pairsWell: { en: "Pairs well with your order", hi: "आपके ऑर्डर के साथ बढ़िया", gu: "તમારા ઓર્ડર સાથે સરસ" },
  subtotal: { en: "Subtotal", hi: "उप-योग", gu: "પેટા સરવાળો" },
  gst: { en: "GST (5%)", hi: "जीएसटी (5%)", gu: "જીએસટી (5%)" },
  delivery: { en: "Delivery fee", hi: "डिलीवरी शुल्क", gu: "ડિલિવરી ચાર્જ" },
  total: { en: "Total", hi: "कुल", gu: "કુલ" },
  checkout: { en: "Checkout", hi: "चेकआउट", gu: "ચેકઆઉટ" },
  agentTitle: { en: "Order by talking — in your language", hi: "बोलकर ऑर्डर करें — अपनी भाषा में", gu: "બોલીને ઓર્ડર કરો — તમારી ભાષામાં" },
  agentSub: {
    en: "Riya, our AI assistant, answers every call, takes the full order, suggests combos and sends it straight to the kitchen.",
    hi: "रिया, हमारी AI असिस्टेंट, हर कॉल उठाती है, पूरा ऑर्डर लेती है, कॉम्बो सुझाती है और सीधे किचन भेजती है।",
    gu: "રિયા, અમારી AI આસિસ્ટન્ટ, દરેક કોલ ઉપાડે છે, આખો ઓર્ડર લે છે, કોમ્બો સૂચવે છે અને સીધો કિચનમાં મોકલે છે.",
  },
  reserveTitle: { en: "Book a table", hi: "टेबल बुक करें", gu: "ટેબલ બુક કરો" },
  reserveSub: { en: "We'll confirm on WhatsApp.", hi: "हम WhatsApp पर कन्फर्म करेंगे।", gu: "અમે WhatsApp પર કન્ફર્મ કરીશું." },
} as const;

export type DictKey = keyof typeof dict;
export const t = (key: DictKey, lang: Lang) => dict[key][lang];

export const LANGS: { id: Lang; label: string }[] = [
  { id: "en", label: "EN" },
  { id: "hi", label: "हिं" },
  { id: "gu", label: "ગુ" },
];
