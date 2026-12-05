import { LogOut, Menu, User as UserIcon } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";
import { SIDEBAR_NAV_ITEMS } from "../../config/navigation";
import { useAuth } from "../../contexts/AuthContext";
import { ThemeToggle } from "../ui/ThemeToggle";

export function Topbar({ onOpenMobileMenu }: { onOpenMobileMenu: () => void }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const activeNav = SIDEBAR_NAV_ITEMS.find((item) =>
    location.pathname.startsWith(item.path)
  );

  const initials = (user?.full_name ?? "ST")
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/85 px-4 backdrop-blur-md sm:px-6 dark:border-slate-800/80 dark:bg-surface-canvasDark/85">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div>
          <h1 className="text-base font-bold tracking-tight text-slate-900 sm:text-lg dark:text-white">
            {activeNav?.label ?? "CareerX AI"}
          </h1>
          <p className="hidden text-xs text-slate-500 sm:block dark:text-slate-400">
            Intelligent Personalized Career Development & Placement Readiness
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2.5">
        <ThemeToggle />

        <button
          type="button"
          onClick={() => navigate("/settings")}
          className="flex items-center gap-2.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-left transition-colors hover:bg-slate-50 dark:border-slate-700/80 dark:bg-surface-elevatedDark dark:hover:bg-slate-800"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand-600 text-xs font-bold text-white">
            {initials || <UserIcon className="h-3.5 w-3.5" />}
          </span>
          <div className="hidden min-w-0 sm:block">
            <p className="flex max-w-[160px] items-center gap-1.5 truncate text-xs font-semibold text-slate-900 dark:text-slate-100">
              <span className="truncate">{user?.full_name}</span>
              {user?.is_demo && (
                <span className="rounded bg-amber-500/20 px-1 py-0.5 text-[9px] font-bold text-amber-600 dark:text-amber-300">
                  DEMO
                </span>
              )}
            </p>
            <p className="max-w-[160px] truncate text-[11px] text-slate-500 dark:text-slate-400">
              {user?.email}
            </p>
          </div>
        </button>

        <button
          type="button"
          onClick={() => {
            logout();
            navigate("/login");
          }}
          title="Sign out"
          aria-label="Sign out"
          className="rounded-xl border border-slate-200 p-2 text-slate-500 transition-colors hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600 dark:border-slate-700/80 dark:text-slate-400 dark:hover:border-rose-500/30 dark:hover:bg-rose-500/10 dark:hover:text-rose-400"
        >
          <LogOut className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}
