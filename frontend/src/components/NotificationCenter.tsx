import { Bell } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";
import api from "../services/api";
import type { AuditList } from "../types/audit";
import { AUDIT_ACTION_LABELS } from "../types/audit";
import type { ClearanceList, ClearanceStudent } from "../types/clearance";

const READ_KEY = "dnsc_hub_read_notices";

type Notice = {
  id: string;
  title: string;
  detail: string;
  to: string;
};

function readIds(): string[] {
  try {
    const parsed = JSON.parse(localStorage.getItem(READ_KEY) ?? "[]") as unknown;
    return Array.isArray(parsed) ? parsed.filter((item) => typeof item === "string") : [];
  } catch {
    return [];
  }
}

export function NotificationCenter({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  const { user } = useAuth();
  const [notices, setNotices] = useState<Notice[]>([]);
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    if (!user) {
      return;
    }
    const controller = new AbortController();
    const apply = (next: Notice[]) => {
      setNotices(next);
      const seen = new Set(readIds());
      setUnread(next.filter((item) => !seen.has(item.id)).length);
    };

    if (user.role === "ADMIN") {
      api
        .get<AuditList>("/api/audit-logs/", { signal: controller.signal, params: { page: 1, page_size: 5 } })
        .then((response) => {
          apply(
            response.data.results.map((entry) => ({
              id: `audit-${entry.id}`,
              title: AUDIT_ACTION_LABELS[entry.action] ?? entry.action,
              detail: `${entry.actor_username || "Unknown"} · ${entry.detail}`,
              to: "/audit-logs",
            })),
          );
        })
        .catch(() => {
          if (!controller.signal.aborted) {
            apply([]);
          }
        });
    } else if (user.role === "STAFF") {
      api
        .get<ClearanceList>("/api/clearance/", {
          signal: controller.signal,
          params: { page: 1, page_size: 5, status: "HOLD" },
        })
        .then((response) => {
          apply(
            response.data.results.map((row) => ({
              id: `hold-${row.student.id}`,
              title: row.student.full_name,
              detail: `${row.student.student_id} needs attention in your office.`,
              to: "/office-clearance",
            })),
          );
        })
        .catch(() => {
          if (!controller.signal.aborted) {
            apply([]);
          }
        });
    } else {
      api
        .get<ClearanceStudent>("/api/clearance/me/", { signal: controller.signal })
        .then((response) => {
          const history = response.data.history ?? [];
          apply(
            history.slice(0, 5).map((event) => ({
              id: `event-${event.id}`,
              title: event.office_name,
              detail: `${event.previous_status} to ${event.new_status}${event.hold_reason ? ` · ${event.hold_reason}` : ""}`,
              to: "/my-clearance",
            })),
          );
        })
        .catch(() => {
          if (!controller.signal.aborted) {
            apply([]);
          }
        });
    }
    return () => controller.abort();
  }, [user]);

  function markRead() {
    const ids = notices.map((item) => item.id);
    localStorage.setItem(READ_KEY, JSON.stringify(ids));
    setUnread(0);
  }

  return (
    <div className="relative">
      <button
        type="button"
        className="relative inline-flex h-10 w-10 items-center justify-center rounded-xl border border-line bg-card text-ink transition-colors hover:border-primary"
        aria-label="Notifications"
        aria-expanded={open}
        onClick={onToggle}
      >
        <Bell size={18} aria-hidden="true" />
        {unread > 0 ? <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-accent" /> : null}
      </button>
      {open ? (
        <div className="absolute right-0 z-30 mt-2 w-80 max-w-[80vw] rounded-2xl border border-line bg-panel p-3 shadow-lg">
          <div className="flex items-center justify-between gap-2 px-1">
            <p className="text-sm font-semibold">Notifications</p>
            <button type="button" className="text-xs font-medium text-primary-soft" onClick={markRead}>
              Mark as read
            </button>
          </div>
          {notices.length === 0 ? (
            <p className="px-1 py-4 text-sm text-muted">No recent clearance or account activity.</p>
          ) : (
            <ul className="mt-2 max-h-80 space-y-1 overflow-y-auto">
              {notices.map((notice) => (
                <li key={notice.id}>
                  <Link
                    to={notice.to}
                    onClick={() => {
                      markRead();
                      onToggle();
                    }}
                    className="block rounded-xl px-3 py-2 transition-colors hover:bg-card"
                  >
                    <p className="text-sm font-medium">{notice.title}</p>
                    <p className="text-xs leading-5 text-muted">{notice.detail}</p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}

