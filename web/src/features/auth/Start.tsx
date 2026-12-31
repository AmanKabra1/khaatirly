import { Link, Navigate } from "react-router";
import { staffStore } from "../../shared/api/client";

/** Where the installed app opens: staff go to their own screen, guests are told to scan. */
export function Start() {
  const staff = staffStore.read();
  if (staff) return <Navigate to={{ owner: "/owner", kitchen: "/kitchen", waiter: "/waiter" }[staff.role]} replace />;
  if (!localStorage.getItem("khaatirly.visitor")) return <Navigate to="/login" replace />;
  return (
    <main className="mx-auto grid min-h-dvh max-w-sm content-center gap-4 p-6 text-center">
      <header className="awning rounded-t-2xl px-5 py-8">
        <h1 className="text-4xl font-semibold">Khaatirly</h1>
      </header>
      <p className="text-lg font-semibold">Sitting at a table?</p>
      <p>Open your phone camera and scan the QR code on the table to see the menu.</p>
      <Link to="/login" className="min-h-11 text-sm underline">Staff sign in</Link>
    </main>
  );
}
