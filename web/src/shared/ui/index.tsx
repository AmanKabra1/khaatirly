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

// The square mark printed on Indian menus and packets. Jain and egg also need the word.
const DIETS: Record<Diet, { name: string; color: string; word?: string }> = {
  veg: { name: "Veg", color: "text-green-700" },
  jain: { name: "Jain", color: "text-green-700", word: "Jain" },
  egg: { name: "Egg", color: "text-amber-700", word: "Egg" },
  nonveg: { name: "Non-veg", color: "text-red-800" },
};

export function DietMark({ diet }: { diet: Diet }) {
  const { name, color, word } = DIETS[diet];
  return (
    <span className={`inline-flex items-center gap-1 align-middle text-xs font-semibold ${color}`}>
      <svg role="img" aria-label={name} viewBox="0 0 16 16" className="size-4 shrink-0 fill-current">
        <title>{name}</title>
        <rect x="1" y="1" width="14" height="14" rx="2" fill="none" stroke="currentColor" strokeWidth="1.5" />
        {diet === "nonveg" ? <path d="M8 4.5 12 11.5H4Z" /> : <circle cx="8" cy="8" r="3.5" />}
      </svg>
      {word && <span aria-hidden="true">{word}</span>}
    </span>
  );
}
