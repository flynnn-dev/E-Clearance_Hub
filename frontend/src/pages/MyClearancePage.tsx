import axios from "axios";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/EmptyState";
import { HoldComments } from "../components/HoldComments";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { StatusBadge } from "../components/StatusBadge";
import { StudentClearanceModal } from "../components/StudentClearanceModal";
import api from "../services/api";
import type { ClearanceStudent } from "../types/clearance";
import { apiErrorMessage } from "../utils/apiError";

function formatWhen(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString();
}

export function MyClearancePage() {
  const [record, setRecord] = useState<ClearanceStudent | null>(null);
  const [missing, setMissing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [detailsOpen, setDetailsOpen] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    api
      .get<ClearanceStudent>("/api/clearance/me/", { signal: controller.signal })
      .then((response) => setRecord(response.data))
      .catch((caught) => {
        if (controller.signal.aborted) {
          return;
        }
        if (axios.isAxiosError(caught) && caught.response?.status === 404) {
          setMissing(true);
          return;
        }
        setError(apiErrorMessage(caught, "Your clearance could not be loaded."));
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  if (loading) {
    return <SkeletonLoader lines={5} />;
  }
  if (error) {
    return <EmptyState title="Clearance unavailable" detail={error} />;
  }
  if (missing || !record) {
    return (
      <EmptyState
        title="No linked student record"
        detail="An administrator can link this account to a student ID. Clearance appears after that link exists."
      />
    );
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">Overall clearance</h2>
            <p className="mt-1 text-sm text-muted">
              {record.student.student_id} · {record.student.full_name}
            </p>
          </div>
          <button type="button" className="rounded-full" onClick={() => setDetailsOpen(true)}>
            <StatusBadge status={record.overall_status} />
          </button>
        </div>
        <p className="mt-3 text-sm leading-6 text-muted">
          HOLD wins over every other status. CLEARED appears only after all four offices approve.{" "}
          {record.overall_status === "CLEARED" ? (
            <Link className="font-semibold text-primary" to="/clearance-slip">
              Open the signed slip.
            </Link>
          ) : (
            "The signed slip appears when every office has approved."
          )}
        </p>
        <div className="mt-3 rounded-xl bg-primary-pale px-4 py-3 text-sm">
          {record.deadline ? (
            <p className="text-ink">
              Clearance deadline: <strong>{record.deadline.deadline_date}</strong> (
              {record.deadline.name} · {record.deadline.working_days} working days from{" "}
              {record.deadline.start_date}, excluding weekends and PH holidays).
            </p>
          ) : (
            <p className="text-muted">
              No clearance deadline has been configured by the administrator yet.
            </p>
          )}
        </div>
        <button type="button" className="mt-4 text-sm font-semibold text-primary" onClick={() => setDetailsOpen(true)}>
          View office clearance
        </button>
      </section>
      <HoldComments offices={record.offices} />
      {detailsOpen ? <StudentClearanceModal source="me" onClose={() => setDetailsOpen(false)} /> : null}
      <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
        <h2 className="text-base font-semibold">History</h2>
        {record.history && record.history.length > 0 ? (
          <ul className="mt-4 space-y-3 text-sm">
            {record.history.map((event) => (
              <li key={event.id} className="rounded-xl bg-primary-pale px-4 py-3">
                <p className="font-medium">
                  {event.office_name}: {event.previous_status} to {event.new_status}
                </p>
                <p className="text-muted">
                  {event.actor_name || "Unknown account"} · {formatWhen(event.created_at)}
                </p>
                {event.new_status === "HOLD" && event.hold_reason ? (
                  <p>What to do: {event.hold_reason}</p>
                ) : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-sm text-muted">No office has changed this clearance yet.</p>
        )}
      </section>
    </div>
  );
}
