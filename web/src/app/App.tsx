import type { ReactNode } from "react";
import { BrowserRouter, NavLink, Navigate, Route, Routes, useNavigate } from "react-router";
import { LoginPage } from "../features/auth/LoginPage";
import { ProfileButton } from "../features/auth/ProfileButton";
import { Start } from "../features/auth/Start";
import { GuestPage } from "../features/guest/GuestPage";
import { KitchenPage } from "../features/kitchen/KitchenPage";
import { OwnerPage } from "../features/owner/OwnerPage";
import { WaiterPage } from "../features/waiter/WaiterPage";
import { OwnerAlerts } from "../features/owner/OwnerAlerts";
import { AlertsCard } from "../shared/AlertsCard";
import { staffStore } from "../shared/api/client";
import { turnPushOff } from "../shared/push";
import { InstallCard } from "../shared/pwa/InstallCard";
import { Button } from "../shared/ui";

const tab = ({ isActive }: { isActive: boolean }) =>
  `flex min-h-11 items-center rounded-xl px-3 font-semibold ${isActive ? "bg-white/15" : "text-white/80 hover:bg-white/10"}`;

function StaffLayout({ children, roles }: { children: ReactNode; roles: string[] }) {
  const navigate = useNavigate();
  const staff = staffStore.read();
  if (!staff) return <Navigate to="/login" replace />;
  if (!roles.includes(staff.role)) return <Navigate to={staff.role === "waiter" ? "/waiter" : "/kitchen"} replace />;
  return (
    <div className="mx-auto max-w-7xl px-4 pb-8">
      <header className="sticky top-0 z-10 -mx-4 mb-4 flex flex-wrap items-center justify-between gap-3 border-b-4 border-orange-400 bg-orange-900 px-4 py-3 text-white print:hidden">
        <strong className="font-display text-xl">{staff.restaurant_name}</strong>
        <nav className="flex items-center gap-2">
          {staff.role === "owner" && <NavLink className={tab} to="/owner">Manage</NavLink>}
          {staff.role !== "waiter" && <NavLink className={tab} to="/kitchen">Kitchen</NavLink>}
          <Button quiet onClick={() => void turnPushOff().catch(() => {}).finally(() => { staffStore.write(null); void navigate("/login"); })}>Sign out</Button>
          <ProfileButton />
        </nav>
      </header>
      <InstallCard why="Open your work screen in one tap. You stay signed in." />
      <AlertsCard role={staff.role} />
      {staff.role === "owner" && <OwnerAlerts />}
      {children}
    </div>
  );
}

export function App() {
  return (
    <div className="min-h-dvh bg-orange-50 text-orange-950">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Start />} />
          <Route path="/t/:qr" element={<GuestPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/kitchen" element={<StaffLayout roles={["owner", "kitchen"]}><KitchenPage /></StaffLayout>} />
          <Route path="/waiter" element={<StaffLayout roles={["waiter"]}><WaiterPage /></StaffLayout>} />
          <Route path="/owner" element={<StaffLayout roles={["owner"]}><OwnerPage /></StaffLayout>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}
