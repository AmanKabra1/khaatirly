import type { RequestKind } from "./api/types";

export const REQUESTS: Record<RequestKind, { icon: string; label: string }> = {
  waiter: { icon: "🙋", label: "Call waiter" },
  water: { icon: "💧", label: "Water" },
  bill: { icon: "🧾", label: "Bring the bill" },
  cutlery: { icon: "🍴", label: "Spoons & napkins" },
  clean: { icon: "🧽", label: "Clean table" },
  help: { icon: "❓", label: "Help" },
};
