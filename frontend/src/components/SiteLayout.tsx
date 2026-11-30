import { useState } from "react";
import {
  ArrowUpRight,
  CarFront,
  Heart,
  LogOut,
  Menu,
  UserRound,
  X,
} from "lucide-react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";

import { logout } from "../api/accounts";
import { getApiErrorMessage } from "../api/client";
import { useAuth } from "../auth/AuthProvider";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  `rounded-full px-3 py-2 text-sm font-semibold transition ${
    isActive
      ? "bg-blue-50 text-blue-800"
      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
  }`;

export function SiteLayout() {
  const { user, setUser } = useAuth();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const handleLogout = async () => {
    try {
      await logout();
      queryClient.clear();
      setUser(null);
      setMenuOpen(false);
      navigate("/", { replace: true });
      toast.success("You’re signed out.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-5 px-4 py-4 sm:px-6 lg:px-8">
          <Link
            to="/"
            className="flex items-center gap-2 text-lg font-black tracking-tight"
            aria-label="Car Sales home"
          >
            <span className="grid size-10 place-items-center rounded-2xl bg-blue-800 text-white">
              <CarFront size={22} />
            </span>
            <span>CAR<span className="text-blue-700">VAULT</span></span>
          </Link>

          <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
            <NavLink to="/cars" className={navLinkClass}>
              Browse cars
            </NavLink>
            {user?.role === "customer" && (
              <>
                <NavLink to="/bookings" className={navLinkClass}>
                  My bookings
                </NavLink>
                <NavLink to="/wishlist" className={navLinkClass}>
                  Wishlist
                </NavLink>
                <NavLink to="/test-drives" className={navLinkClass}>
                  Test drives
                </NavLink>
              </>
            )}
            {(user?.role === "staff" || user?.role === "admin") && (
              <NavLink to="/admin" className={navLinkClass}>
                Management
              </NavLink>
            )}
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            {user ? (
              <>
                <Link to="/profile" className="button-secondary">
                  <UserRound size={17} aria-hidden="true" />
                  {user.full_name.split(" ")[0]}
                </Link>
                <button
                  className="button-secondary"
                  onClick={() => void handleLogout()}
                  type="button"
                >
                  <LogOut size={16} aria-hidden="true" />
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="text-sm font-bold text-slate-700 hover:text-blue-800"
                >
                  Sign in
                </Link>
                <Link to="/register" className="button-primary">
                  Get started <ArrowUpRight size={16} aria-hidden="true" />
                </Link>
              </>
            )}
          </div>

          <button
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            aria-expanded={menuOpen}
            className="grid size-10 place-items-center rounded-xl border border-slate-200 md:hidden"
            onClick={() => setMenuOpen((open) => !open)}
            type="button"
          >
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
        {menuOpen && (
          <nav
            className="grid gap-1 border-t border-slate-100 px-4 py-3 md:hidden"
            aria-label="Mobile"
          >
            <NavLink
              to="/cars"
              className={navLinkClass}
              onClick={() => setMenuOpen(false)}
            >
              Browse cars
            </NavLink>
            {user?.role === "customer" && (
              <>
                <NavLink
                  to="/bookings"
                  className={navLinkClass}
                  onClick={() => setMenuOpen(false)}
                >
                  My bookings
                </NavLink>
                <NavLink
                  to="/wishlist"
                  className={navLinkClass}
                  onClick={() => setMenuOpen(false)}
                >
                  <Heart className="mr-2 inline" size={15} /> Wishlist
                </NavLink>
                <NavLink
                  to="/test-drives"
                  className={navLinkClass}
                  onClick={() => setMenuOpen(false)}
                >
                  Test drives
                </NavLink>
              </>
            )}
            {(user?.role === "staff" || user?.role === "admin") && (
              <NavLink
                to="/admin"
                className={navLinkClass}
                onClick={() => setMenuOpen(false)}
              >
                Management
              </NavLink>
            )}
            {user ? (
              <>
                <NavLink
                  to="/profile"
                  className={navLinkClass}
                  onClick={() => setMenuOpen(false)}
                >
                  My profile
                </NavLink>
                <button
                  className={`${navLinkClass({ isActive: false })} text-left`}
                  onClick={() => void handleLogout()}
                  type="button"
                >
                  <LogOut className="mr-2 inline" size={15} /> Sign out
                </button>
              </>
            ) : (
              <div className="flex gap-2 pt-2">
                <Link to="/login" className="button-secondary flex-1">
                  Sign in
                </Link>
                <Link to="/register" className="button-primary flex-1">
                  Get started
                </Link>
              </div>
            )}
          </nav>
        )}
      </header>

      <main>
        <Outlet />
      </main>

      <footer className="mt-20 border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-8 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <p>© {new Date().getFullYear()} CarVault. Find your next drive.</p>
          <Link to="/cars" className="font-semibold text-blue-800">
            Explore the collection <ArrowUpRight className="inline" size={15} />
          </Link>
        </div>
      </footer>
    </div>
  );
}
