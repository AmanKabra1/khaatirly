import { newKey } from "./cart";

export const VISITOR_KEY = "khaatirly.visitor";

/** A random key kept on this phone. No name or number is asked for. */
export function visitorKey() {
  let key = localStorage.getItem(VISITOR_KEY);
  if (!key) localStorage.setItem(VISITOR_KEY, (key = newKey()));
  return key;
}
