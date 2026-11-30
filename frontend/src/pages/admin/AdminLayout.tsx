import { BarChart3, CalendarCheck, CarFront, CreditCard, Users } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../../auth/AuthProvider";

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `rounded-xl px-3 py-2 text-sm font-bold transition ${
    isActive
      ? "bg-blue-800 text-white"
      : "text-slate-600 hover:bg-blue-50 hover:text-blue-800"
  }`;

export default function AdminLayout() {
  const { user } = useAuth();
  const adminLinks = user?.role === "admin";

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-7">
        <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
          CarVault operations
        </p>
        <h1 className="mt-2 text-3xl font-black">Management workspace</h1>
      </header>
      <div className="grid gap-7 lg:grid-cols-[220px_1fr]">
        <nav
          aria-label="Management"
          className="flex flex-wrap content-start gap-2 lg:flex-col"
        >
          <NavLink end to="/admin" className={linkClass}>
            <BarChart3 className="mr-2 inline" size={17} aria-hidden="true" />
            Dashboard
          </NavLink>
          <NavLink to="/admin/cars" className={linkClass}>
            <CarFront className="mr-2 inline" size={17} aria-hidden="true" />
            Cars
          </NavLink>
          <NavLink to="/admin/bookings" className={linkClass}>
            <CalendarCheck className="mr-2 inline" size={17} aria-hidden="true" />
            Bookings
          </NavLink>
          <NavLink to="/admin/test-drives" className={linkClass}>
            <CalendarCheck className="mr-2 inline" size={17} aria-hidden="true" />
            Test drives
          </NavLink>
          {adminLinks && (
            <>
              <NavLink to="/admin/payments" className={linkClass}>
                <CreditCard className="mr-2 inline" size={17} aria-hidden="true" />
                Payments
              </NavLink>
              <NavLink to="/admin/users" className={linkClass}>
                <Users className="mr-2 inline" size={17} aria-hidden="true" />
                Users
              </NavLink>
            </>
          )}
        </nav>
        <section className="min-w-0">
          <Outlet />
        </section>
      </div>
    </div>
  );
}
