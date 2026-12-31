import { CircleQuestionMark, GlassWater, Hand, ReceiptText, SprayCan, Utensils, type LucideIcon } from "lucide-react";
import type { RequestKind } from "./api/types";

export const REQUESTS: Record<RequestKind, { Icon: LucideIcon; label: string }> = {
  waiter: { Icon: Hand, label: "Call waiter" },
  water: { Icon: GlassWater, label: "Water" },
  bill: { Icon: ReceiptText, label: "Bring the bill" },
  cutlery: { Icon: Utensils, label: "Spoons & napkins" },
  clean: { Icon: SprayCan, label: "Clean table" },
  help: { Icon: CircleQuestionMark, label: "Help" },
};
