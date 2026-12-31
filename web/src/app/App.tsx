import type { ReactNode } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes, useNavigate } from "react-router";
import { LoginPage } from "../features/auth/LoginPage";
import { GuestPage } from "../features/guest/GuestPage";
import { KitchenPage } from "../features/kitchen/KitchenPage";
import { OwnerPage } from "../features/owner/OwnerPage";
import { WaiterPage } from "../features/waiter/WaiterPage";
import { staffStore } from "../shared/api/client";
import { Button } from "../shared/ui";

function StaffLayout({ children, roles }: { children: ReactNode; roles: string[] }) {
  const navigate = useNavigate();
  const staff = staffStore.read();
  if (!staff) return <Navigate to="/login" replace />;
  if (!roles.includes(staff.role)) return <Navigate to={staff.role === "waiter" ? "/waiter" : "/kitchen"} replace />;
  return (
    <div className="mx-auto max-w-7xl px-4 pb-8">
      <header className="sticky top-0 z-10 -mx-4 mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-orange-900/10 bg-orange-50/90 px-4 py-3 backdrop-blur print:hidden">
        <strong className="text-lg">{staff.restaurant_name}</strong>
        <nav className="flex items-center gap-4">
          {staff.role === "owner" && <Link className="underline" to="/owner">Manage</Link>}
          {staff.role !== "waiter" && <Link className="underline" to="/kitchen">Kitchen</Link>}
          <Button quiet onClick={() => { staffStore.write(null); void navigate("/login"); }}>Sign out</Button>
        </nav>
      </header>
      {children}
    </div>
  );
}

export function App() {
  return (
    <div className="min-h-dvh bg-orange-50 text-orange-950">
      <BrowserRouter>
        <Routes>
          <Route path="/t/:qr" element={<GuestPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/kitchen" element={<StaffLayout roles={["owner", "kitchen"]}><KitchenPage /></StaffLayout>} />
          <Route path="/waiter" element={<StaffLayout roles={["waiter"]}><WaiterPage /></StaffLayout>} />
          <Route path="/owner" element={<StaffLayout roles={["owner"]}><OwnerPage /></StaffLayout>} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}
