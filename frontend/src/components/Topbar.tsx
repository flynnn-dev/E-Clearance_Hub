import { Menu, PanelLeftClose, PanelLeftOpen, Search, UserRound } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";
import { navigationFor } from "../features/navigation/nav";
import api from "../services/api";
import type { ClearanceDeadline } from "../types/clearance";
import { DnscLogo } from "./DnscLogo";
import { NotificationCenter } from "./NotificationCenter";

type TopbarProps = {
  onMenu: () => void;
  onLogout: () => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
};

export function Topbar({ onMenu, onLogout, collapsed, onToggleCollapse }: TopbarProps) {
  const { user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [noticeOpen, setNoticeOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [periodName, setPeriodName] = useState("");
  const menuRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  const current = user ? navigationFor(user).find((item) => item.to === location.pathname) : undefined;
  const matches = user
    ? navigationFor(user).filter((item) => item.label.toLowerCase().includes(query.trim().toLowerCase()))
    : [];

  useEffect(() => {
    function handlePointer(event: MouseEvent) {
      if (!menuRef.current?.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }
    if (menuOpen) {
      document.addEventListener("mousedown", handlePointer);
    }
    return () => document.removeEventListener("mousedown", handlePointer);
  }, [menuOpen]);

  useEffect(() => {
    setNoticeOpen(false);
    setMenuOpen(false);
    setSearchOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        searchRef.current?.focus();
        setSearchOpen(true);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    api
      .get<{ period: ClearanceDeadline | null }>("/api/clearance/settings/", { signal: controller.signal })
      .then((response) => setPeriodName(response.data.period?.name ?? ""))
      .catch(() => {
        if (!controller.signal.aborted) {
          setPeriodName("");
        }
      });
    return () => controller.abort();
  }, []);

  if (!user) {
    return null;
  }

  const quick =
    user.role === "ADMIN"
      ? { to: "/clearance", label: "Review" }
      : user.role === "STAFF"
        ? { to: "/office-clearance", label: "Sign off" }
        : { to: "/my-clearance", label: "My status" };

  return (
    <header className="sticky top-0 z-20 flex h-20 items-center gap-3 border-b border-line bg-panel px-4 lg:px-6">
      <div className="flex shrink-0 items-center gap-3">
        <button
          type="button"
          className="hidden h-10 w-10 items-center justify-center rounded-xl border border-line lg:inline-flex"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          onClick={onToggleCollapse}
        >
          {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
        </button>
        <button
          type="button"
          className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-line lg:hidden"
          aria-label="Open menu"
          onClick={onMenu}
        >
          <Menu size={18} />
        </button>
        <DnscLogo size={32} className="hidden sm:block lg:hidden" />
        <div className="hidden w-64 min-w-0 flex-col justify-center sm:flex">
          <p className="truncate text-base font-semibold leading-5 text-ink">{current?.label ?? "DNSC e-Clearance Hub"}</p>
          <p className="truncate text-xs leading-4 text-muted">{current?.detail}</p>
        </div>
      </div>
      <div className="relative hidden min-w-0 flex-1 md:block lg:max-w-md">
        <Search className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-muted" size={16} />
        <input
          ref={searchRef}
          value={query}
          placeholder="Search or type a command..."
          className="h-10 w-full min-w-0 rounded-xl border border-line bg-card pr-16 pl-9 text-sm outline-none focus:border-primary"
          onFocus={() => setSearchOpen(true)}
          onBlur={() => window.setTimeout(() => setSearchOpen(false), 150)}
          onChange={(event) => {
            setQuery(event.target.value);
            setSearchOpen(true);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" && matches[0]) {
              navigate(matches[0].to);
              setSearchOpen(false);
              setQuery("");
            }
          }}
        />
        <span className="absolute top-1/2 right-2 inline-flex h-5 -translate-y-1/2 items-center rounded-md border border-line px-1.5 text-[10px] leading-none text-muted">
          Ctrl K
        </span>
        {searchOpen && query.trim() ? (
          <ul className="absolute z-30 mt-2 w-full rounded-xl border border-line bg-panel p-1 shadow-lg">
            {matches.length === 0 ? (
              <li className="px-3 py-2 text-sm text-muted">No matching page.</li>
            ) : (
              matches.map((item) => (
                <li key={item.to}>
                  <button
                    type="button"
                    className="w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-card"
                    onMouseDown={() => {
                      navigate(item.to);
                      setQuery("");
                      setSearchOpen(false);
                    }}
                  >
                    {item.label}
                  </button>
                </li>
              ))
            )}
          </ul>
        ) : null}
      </div>
      <div className="ml-auto flex shrink-0 items-center gap-3">
        <p className="hidden h-10 max-w-52 items-center overflow-hidden rounded-xl border border-line bg-card px-3 text-xs text-ellipsis whitespace-nowrap text-muted xl:inline-flex">
          {periodName || "No clearance period"}
        </p>
        <Link
          to={quick.to}
          className="hidden h-10 items-center justify-center rounded-xl bg-primary px-4 text-sm font-semibold whitespace-nowrap text-white sm:inline-flex"
        >
          {quick.label}
        </Link>
        <NotificationCenter open={noticeOpen} onToggle={() => setNoticeOpen((value) => !value)} />
        <div className="relative shrink-0" ref={menuRef}>
          <button
            type="button"
            className="flex h-10 items-center gap-2 rounded-xl border border-line bg-card px-2 text-sm"
            aria-expanded={menuOpen}
            onClick={() => {
              setMenuOpen((open) => !open);
              setNoticeOpen(false);
            }}
          >
            <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-[#047857] text-xs font-semibold text-white">
              <UserRound size={14} aria-hidden="true" />
            </span>
            <span className="hidden w-28 min-w-0 text-left lg:block">
              <span className="block truncate text-xs font-semibold leading-4">{user.full_name}</span>
              <span className="block truncate text-[11px] leading-4 text-muted">{user.role}</span>
            </span>
          </button>
          {menuOpen ? (
            <div className="absolute right-0 z-30 mt-2 w-56 rounded-xl border border-line bg-panel p-2 shadow-lg">
              <p className="px-2 py-1 text-sm font-semibold">{user.full_name}</p>
              <p className="px-2 pb-2 text-xs text-muted">{user.email || user.username}</p>
              <Link className="block rounded-lg px-2 py-2 text-sm hover:bg-card" to="/profile" onClick={() => setMenuOpen(false)}>
                Profile
              </Link>
              <button
                type="button"
                className="w-full rounded-lg px-2 py-2 text-left text-sm hover:bg-card"
                onClick={() => {
                  setMenuOpen(false);
                  onLogout();
                }}
              >
                Sign out
              </button>
            </div>
          ) : null}
        </div>
      </div>
    </header>
  );
}
