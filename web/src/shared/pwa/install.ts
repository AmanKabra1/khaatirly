/** The browser offers installing once, early. Keep the offer until a screen wants it. */
export interface InstallEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

let offer: InstallEvent | null = null;
const listeners = new Set<() => void>();
const changed = () => listeners.forEach((tell) => tell());

export function watchForInstall() {
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    offer = event as InstallEvent;
    changed();
  });
  window.addEventListener("appinstalled", () => {
    offer = null;
    changed();
  });
}

export const installOffer = () => offer;
export function onOfferChange(tell: () => void) {
  listeners.add(tell);
  return () => void listeners.delete(tell);
}

export const installed = () =>
  window.matchMedia("(display-mode: standalone)").matches ||
  (navigator as { standalone?: boolean }).standalone === true;

// iPhones have no install button. The guest has to use the Share menu.
export const isIos = () => /iphone|ipad|ipod/i.test(navigator.userAgent);
