const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", trailingZeroDisplay: "stripIfInteger" } as Intl.NumberFormatOptions);

export const formatPaise = (paise: number) => rupees.format(paise / 100);
/** "240.50" to 24050. Returns null if it is not a price. */
export function toPaise(text: string): number | null {
  return /^\d{1,5}(\.\d{1,2})?$/.test(text.trim()) ? Math.round(Number(text) * 100) : null;
}
