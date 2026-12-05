import { X } from "lucide-react";
import { AccountSupportMenu } from "./AccountSupportMenu";
import { DnscLogo } from "./DnscLogo";
import { NavLink } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";
import { navigationSections } from "../features/navigation/nav";

type SidebarProps = {
  open: boolean;
  collapsed: boolean;
  onClose: () => void;
  onLogout: () => void;
};

export function Sidebar({ open, collapsed, onClose, onLogout }: SidebarProps) {
  const { user } = useAuth();
  if (!user) {
    return null;
  }

  const sections = navigationSections(user);

  return (
    <>
      {open ? (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          aria-label="Close menu"
          onClick={onClose}
        />
      ) : null}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-line bg-sidebar transition-[width,transform] duration-200 ${
          open ? "translate-x-0" : "-translate-x-full"
        } lg:translate-x-0 ${collapsed ? "lg:w-[4.5rem]" : "lg:w-64"}`}
      >
        <div className={`flex h-20 shrink-0 items-center gap-3 border-b border-line px-4 ${collapsed ? "lg:justify-center" : ""}`}>
          <DnscLogo size={40} />
          <div className={`min-w-0 flex-1 ${collapsed ? "lg:hidden" : ""}`}>
            <p className="text-sm font-semibold leading-5 text-ink">DNSC</p>
            <p className="truncate text-sm font-semibold leading-5 text-ink">e-Clearance Hub</p>
          </div>
          <button
            type="button"
            className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-muted hover:bg-elevated hover:text-ink lg:hidden"
            aria-label="Close menu"
            onClick={onClose}
          >
            <X size={18} />
          </button>
        </div>
        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {sections.map((section) => (
            <div key={section.label}>
              <p className={`px-3 pb-1 text-[11px] font-semibold tracking-wider text-muted ${collapsed ? "lg:hidden" : ""}`}>
                {section.label}
              </p>
              <div className="space-y-1.5">
                {section.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      title={item.label}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                          isActive ? "bg-elevated text-ink" : "text-[#d7ebe3] hover:bg-elevated hover:text-ink"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon size={18} aria-hidden="true" className={isActive ? "text-primary" : "text-[#c5ddd2]"} />
                          <span className={collapsed ? "lg:sr-only" : ""}>{item.label}</span>
                        </>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>
        <div className="shrink-0 border-t border-line p-3">
          <AccountSupportMenu collapsed={collapsed} onNavigate={onClose} onLogout={onLogout} />
        </div>
      </aside>
    </>
  );
}
