import { useSyncExternalStore } from "react";
import { useQuery } from "@tanstack/react-query";
import { staffCall, staffStore } from "./api/client";
import type { Board } from "./api/types";

const KEY = "khaatirly.handsOn";
const listeners = new Set<() => void>();
const chosen = () => localStorage.getItem(KEY) === "yes";

export function chooseHandsOn(on: boolean) {
  localStorage.setItem(KEY, on ? "yes" : "no");
  listeners.forEach((tell) => tell());
}

/**
 * Who may press the work buttons on this screen. The owner only watches, unless they
 * choose to help or no waiter is on duty. Carrying food belongs to a waiter if there is one.
 */
export function useHandsOn() {
  const wants = useSyncExternalStore((tell) => {
    listeners.add(tell);
    return () => void listeners.delete(tell);
  }, chosen);
  const board = useQuery({ queryKey: ["board"], queryFn: () => staffCall<Board>("/floor/board"), refetchInterval: 5_000 });
  const owner = staffStore.read()?.role === "owner";
  const noWaiter = !!board.data && !board.data.waiters.some((w) => w.on_duty);
  return { owner, noWaiter, wants, work: !owner || wants || noWaiter, serve: noWaiter || (owner && wants) };
}
