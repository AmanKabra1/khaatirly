import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";
import type { Diet } from "../api/types";

export function Button({ className = "", quiet = false, ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { quiet?: boolean }) {
  const look = quiet
    ? "border border-orange-900/25 bg-white text-orange-950 hover:bg-orange-100"
    : "bg-orange-900 text-white shadow-sm hover:bg-orange-800";
  return (
    <button
      {...props}
      className={`min-h-11 cursor-pointer whitespace-nowrap rounded-xl px-4 font-semibold transition focus-visible:ring-2 focus-visible:ring-orange-600 focus-visible:ring-offset-2 focus-visible:outline-none active:scale-95 disabled:cursor-not-allowed disabled:opacity-40 ${look} ${className}`}
    />
  );
}

export function Field({ label, ...props }: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return (
    <label className="grid gap-1 text-sm font-medium">
      {label}
      <input {...props} className="min-h-11 rounded-lg border border-orange-900/30 bg-white px-3 text-base" />
    </label>
  );
}

export function ErrorText({ error }: { error: Error | null | undefined }) {
  return error ? <p role="alert" className="text-sm font-medium text-red-700">{error.message}</p> : null;
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl border border-orange-900/10 bg-white p-4 shadow-sm ${className}`}>{children}</div>;
}

const DIETS: Record<Diet, [string, string]> = {
  veg: ["Veg", "text-green-700 border-green-700"],
  jain: ["Jain", "text-green-700 border-green-700"],
  egg: ["Egg", "text-amber-700 border-amber-700"],
  nonveg: ["Non-veg", "text-red-700 border-red-700"],
};

export function DietMark({ diet }: { diet: Diet }) {
  const [text, color] = DIETS[diet];
  return <span className={`rounded border px-1.5 text-xs font-semibold ${color}`}>{text}</span>;
}
