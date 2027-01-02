/** Notifications that arrive with the app closed or the phone locked. */
import { staffCall } from "./api/client";

export const pushSupported = () =>
  "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

const bytes = (key: string) =>
  Uint8Array.from(atob(key.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));

async function current() {
  const worker = await navigator.serviceWorker.getRegistration();
  return worker ? worker.pushManager.getSubscription() : null;
}

export const pushOn = async () =>
  pushSupported() && Notification.permission === "granted" && !!(await current());

export async function turnPushOn() {
  if ((await Notification.requestPermission()) !== "granted") {
    throw new Error("Notifications are blocked. Allow them in the browser's settings for this site.");
  }
  const { key } = await staffCall<{ key: string }>("/push/key");
  const worker = await navigator.serviceWorker.ready;
  let subscription = await worker.pushManager.getSubscription();
  try {
    subscription ??= await worker.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(key) });
  } catch {
    throw new Error("This browser would not turn them on. In Brave, allow Google services for push messaging.");
  }
  await staffCall("/push/subscription", { method: "PUT", body: subscription.toJSON() });
}

/** On sign out, so the next person's news does not arrive here. */
export async function turnPushOff() {
  if (!pushSupported()) return;
  const subscription = await current();
  if (!subscription) return;
  await staffCall("/push/unsubscribe", { method: "POST", body: { endpoint: subscription.endpoint } }).catch(() => {});
  await subscription.unsubscribe();
}
