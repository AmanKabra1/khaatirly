/** A different sound and vibration for each kind of news. */
import { useEffect, useRef } from "react";

export type AlertKind = "approval" | "order" | "ready" | "call" | "money" | "update";

// Each tune is a list of [pitch, start, length] in seconds.
type Tune = { notes: [number, number, number][]; buzz: number[] };

export const ALERTS: Record<AlertKind, Tune & { label: string }> = {
  approval: { label: "Order to approve", buzz: [500, 200, 500], notes: [[523, 0, 0.3], [523, 0.45, 0.3], [784, 0.9, 0.5]] },
  order: { label: "New order", buzz: [200, 100, 200], notes: [[440, 0, 0.15], [660, 0.18, 0.15], [880, 0.36, 0.3]] },
  ready: { label: "Food ready", buzz: [600], notes: [[988, 0, 0.25], [740, 0.3, 0.5]] },
  call: { label: "Table is calling", buzz: [200, 100, 200, 100, 200], notes: [[1319, 0, 0.12], [1319, 0.2, 0.12], [1319, 0.4, 0.12]] },
  money: { label: "Money to collect", buzz: [100, 50, 100, 50, 400], notes: [[1047, 0, 0.1], [1319, 0.12, 0.1], [1568, 0.24, 0.1], [2093, 0.36, 0.35]] },
  update: { label: "Your order changed", buzz: [150], notes: [[660, 0, 0.15], [880, 0.2, 0.25]] },
};

let audio: AudioContext | null = null;

/** Browsers allow sound only after the screen was touched once. */
function ready(): AudioContext | null {
  try {
    audio ??= new AudioContext();
    if (audio.state === "suspended") void audio.resume();
    return audio;
  } catch {
    return null;
  }
}

if (typeof window !== "undefined") window.addEventListener("pointerdown", () => void ready());

export function ring(kind: AlertKind) {
  const { notes, buzz } = ALERTS[kind];
  navigator.vibrate?.(buzz);
  const context = ready();
  if (!context) return;
  for (const [pitch, start, length] of notes) {
    const tone = context.createOscillator();
    tone.frequency.value = pitch;
    tone.connect(context.destination);
    tone.start(context.currentTime + start);
    tone.stop(context.currentTime + start + length);
  }
}

/** Rings once for news that was not there before. Nothing rings for what was already waiting. */
export function useAlerts(news: { key: string; kind: AlertKind }[] | undefined) {
  const seen = useRef<Set<string> | null>(null);
  useEffect(() => {
    if (!news) return;
    if (seen.current) {
      const fresh = new Set(news.filter((n) => !seen.current!.has(n.key)).map((n) => n.kind));
      // Two kinds at once play one after the other.
      [...fresh].forEach((kind, i) => setTimeout(() => ring(kind), i * 1_500));
    }
    seen.current = new Set(news.map((n) => n.key));
  }, [news]);
}
