import { ChevronDown, CircleHelp, LogOut, Settings2, UserRound } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";

type AccountSupportMenuProps = {
  collapsed: boolean;
  onNavigate: () => void;
  onLogout: () => void;
};

type AccountLink = {
  to: string;
  label: string;
  icon: LucideIcon;
};

const links: AccountLink[] = [
  { to: "/help", label: "Help Center", icon: CircleHelp },
  { to: "/profile", label: "My Profile", icon: UserRound },
  { to: "/settings", label: "Preferences", icon: Settings2 },
];

export function AccountSupportMenu({ collapsed, onNavigate, onLogout }: AccountSupportMenuProps) {
  const { user } = useAuth();
  const location = useLocation();
  const items = links.filter((item) => item.to !== "/settings" || user?.role === "ADMIN");
  const onAccountPage = items.some((item) => item.to === location.pathname);
  const [open, setOpen] = useState(onAccountPage);

  useEffect(() => {
    setOpen(onAccountPage);
  }, [onAccountPage]);

  return (
    <div>
      <button
        type="button"
        className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium text-[#d7ebe3] transition-colors hover:bg-elevated hover:text-ink"
        aria-expanded={open}
        title="Account & Support"
        onClick={() => setOpen((value) => !value)}
      >
        <UserRound size={18} aria-hidden="true" />
        <span className={`min-w-0 flex-1 ${collapsed ? "lg:sr-only" : ""}`}>Account & Support</span>
        <ChevronDown
          size={16}
          aria-hidden="true"
          className={`shrink-0 transition-transform duration-200 ${open ? "rotate-180" : ""} ${collapsed ? "lg:hidden" : ""}`}
        />
      </button>
      <div className={`grid transition-[grid-template-rows] duration-200 ease-out ${open ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}>
        <div className="overflow-hidden">
          <div className={`mt-1 space-y-1 border-l border-line py-1 pl-2 ${collapsed ? "lg:ml-0 lg:border-transparent lg:pl-0" : "ml-4"}`}>
            {items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  title={item.label}
                  onClick={(event) => {
                    event.stopPropagation();
                    onNavigate();
                  }}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors ${
                      isActive ? "bg-elevated text-ink" : "text-muted hover:bg-elevated hover:text-ink"
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon size={18} aria-hidden="true" className={isActive ? "text-primary" : undefined} />
                      <span className={collapsed ? "lg:sr-only" : ""}>{item.label}</span>
                    </>
                  )}
                </NavLink>
              );
            })}
            <button
              type="button"
              title="Sign out"
              className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-sm font-medium text-hold transition-colors hover:bg-[#3a1c22]"
              onClick={(event) => {
                event.stopPropagation();
                onLogout();
              }}
            >
              <LogOut size={18} aria-hidden="true" />
              <span className={collapsed ? "lg:sr-only" : ""}>Sign out</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
