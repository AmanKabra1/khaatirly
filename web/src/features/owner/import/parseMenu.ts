import type { Diet } from "../../../shared/api/types";

export interface Draft {
  category: string;
  name: string;
  price: string; // rupees, as typed
  diet: Diet;
  description: string;
}

/** A guess from the name. The owner must check it. */
export function guessDiet(name: string): Diet {
  if (/\b(chicken|mutton|fish|prawn|lamb|meat|keema|murg|gosht)\b/i.test(name)) return "nonveg";
  if (/\b(egg|anda|omelette?)\b/i.test(name)) return "egg";
  return "veg";
}

// "Paneer Tikka ..... ₹240/-". The price is the last number on the line.
const PRICED = /^(.*?[^\s.,₹\-:])[\s.\-:_|·…]*(?:₹|rs\.?|inr)?\s*(?<![\d.])(\d{1,5}(?:\.\d{1,2})?)\s*(?:\/-)?\s*$/i;

/** Turns menu text into drafts. A line without a price is read as a heading. */
export function parseMenuText(text: string): Draft[] {
  const drafts: Draft[] = [];
  let category = "Menu";
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.replace(/\s+/g, " ").trim();
    if (!/\p{L}{2}|\p{L} \p{L}{2}|^\d \p{L}{2}/u.test(line)) continue;
    const match = line.match(PRICED);
    if (match) {
      const name = match[1].replace(/[\s.\-:_|·…₹]+$/, "").slice(0, 80);
      drafts.push({ category, name, price: match[2], diet: guessDiet(name), description: "" });
    } else if (line.length <= 40) {
      category = line.replace(/[^\p{L}\p{M}\p{N} &()]/gu, "").trim() || category;
    }
  }
  return drafts;
}
