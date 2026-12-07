import { X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "../features/auth/AuthProvider";
import api from "../services/api";
import type { ClearanceStudent, OfficeDecision } from "../types/clearance";
import { apiErrorMessage } from "../utils/apiError";
import { EmptyState } from "./EmptyState";
import { OfficeStatusList } from "./OfficeStatusList";
import { SkeletonLoader } from "./SkeletonLoader";
import { StatusBadge } from "./StatusBadge";

type StudentClearanceModalProps = {
  studentPk?: number;
  source?: "me";
  onClose: () => void;
  onUpdate?: (record: ClearanceStudent) => void;
};

function currentOffices(offices: OfficeDecision[]) {
  const byCode = new Map<string, OfficeDecision>();
  for (const office of offices) {
    const existing = byCode.get(office.office_code);
    if (!existing || office.id > existing.id) {
      byCode.set(office.office_code, office);
    }
  }
  return [...byCode.values()];
}

function formatWhen(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export function StudentClearanceModal({ studentPk, source, onClose, onUpdate }: StudentClearanceModalProps) {
  const { user } = useAuth();
  const [detail, setDetail] = useState<ClearanceStudent | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [historyOpen, setHistoryOpen] = useState(false);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onCloseRef.current();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener("keydown", onKey);
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const path = source === "me" ? "/api/clearance/me/" : `/api/clearance/students/${studentPk}/`;
    setLoading(true);
    setError("");
    setDetail(null);
    setHistoryOpen(false);
    api
      .get<ClearanceStudent>(path, { signal: controller.signal })
      .then((response) => setDetail(response.data))
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "This student's clearance could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [source, studentPk]);

  const offices = detail ? currentOffices(detail.offices) : [];
  const canUpdate = Boolean(onUpdate && user && user.role !== "STUDENT" && offices.some((office) => office.id));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-4 py-6" onMouseDown={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="student-clearance-title"
        className="flex max-h-[85vh] w-full max-w-[560px] flex-col overflow-hidden rounded-2xl border border-line bg-[#052e2b] shadow-lg"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="brand-gradient h-1" />
        <div className="flex items-start justify-between gap-4 px-6 pt-5">
          <h2 id="student-clearance-title" className="text-lg font-semibold">
            Student Clearance Details
          </h2>
          <button type="button" className="rounded-lg p-1 text-muted hover:text-ink" aria-label="Close" onClick={onClose}>
            <X size={18} />
          </button>
        </div>
        <div className="overflow-y-auto px-6 pt-4 pb-6">
          {loading ? <SkeletonLoader lines={4} /> : null}
          {error ? <EmptyState title="Clearance details unavailable" detail={error} /> : null}
          {detail ? (
            <>
              <div className="rounded-2xl bg-elevated px-4 py-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-sm text-muted">{detail.student.student_id}</p>
                    <p className="mt-1 text-base font-semibold">{detail.student.full_name}</p>
                    <p className="mt-2 text-sm text-muted">{detail.student.program}</p>
                    <p className="text-sm text-muted">Year {detail.student.year_level}</p>
                  </div>
                  <StatusBadge status={detail.overall_status} />
                </div>
              </div>
              <div className="mt-4">
                {offices.length === 0 ? (
                  <EmptyState title="No office clearance" detail="This student has no office clearance records yet." />
                ) : (
                  <OfficeStatusList offices={offices} tone="panel" />
                )}
              </div>
              {historyOpen ? (
                <div className="mt-4 rounded-2xl bg-elevated px-4 py-4 text-sm">
                  {detail.history && detail.history.length > 0 ? (
                    <ul className="space-y-3">
                      {detail.history.map((event) => (
                        <li key={event.id}>
                          <p className="font-medium">
                            {event.office_name}: {event.previous_status} to {event.new_status}
                          </p>
                          <p className="text-muted">
                            {event.actor_name || "Unknown account"} · {formatWhen(event.created_at)}
                          </p>
                          {event.new_status === "HOLD" && event.hold_reason ? (
                            <p className="text-ink">What to do: {event.hold_reason}</p>
                          ) : null}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-muted">No office has changed this clearance yet.</p>
                  )}
                </div>
              ) : null}
              <div className="mt-5 flex flex-wrap justify-end gap-2">
                <button
                  type="button"
                  className="rounded-xl border border-line px-4 py-2 text-sm font-semibold"
                  onClick={() => setHistoryOpen((open) => !open)}
                >
                  {historyOpen ? "Hide history" : "View history"}
                </button>
                {canUpdate && detail ? (
                  <button
                    type="button"
                    className="rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-white"
                    onClick={() => onUpdate?.(detail)}
                  >
                    Update
                  </button>
                ) : null}
                <button
                  type="button"
                  className="rounded-xl border border-line px-4 py-2 text-sm font-semibold"
                  onClick={onClose}
                >
                  Close
                </button>
              </div>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}
