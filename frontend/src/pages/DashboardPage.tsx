import axios from "axios";
import { CalendarDays, Database, GraduationCap, Hash, ShieldCheck, UserRound } from "lucide-react";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { ClearanceProgressChart } from "../components/charts/ClearanceProgressChart";
import { DashboardCard } from "../components/DashboardCard";
import { EmptyState } from "../components/EmptyState";
import { HoldComments } from "../components/HoldComments";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { StatusBadge } from "../components/StatusBadge";
import { StudentClearanceModal } from "../components/StudentClearanceModal";
import { useAuth } from "../features/auth/AuthProvider";
import { RoleAnalytics } from "../features/dashboard/RoleAnalytics";
import api from "../services/api";
import type { ClearanceStudent } from "../types/clearance";
import type { StudentRecord } from "../types/student";
import { apiErrorMessage } from "../utils/apiError";

export function DashboardPage() {
  const { user } = useAuth();
  if (!user) {
    return null;
  }
  if (user.role === "ADMIN" || user.role === "STAFF") {
    return <RoleAnalytics />;
  }
  return <StudentDashboard />;
}

function StudentDashboard() {
  const { user } = useAuth();
  const [record, setRecord] = useState<StudentRecord | null>(null);
  const [clearance, setClearance] = useState<ClearanceStudent | null>(null);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [missing, setMissing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      api.get<StudentRecord>("/api/students/me/", { signal: controller.signal }),
      api.get<ClearanceStudent>("/api/clearance/me/", { signal: controller.signal }),
    ])
      .then(([studentResponse, clearanceResponse]) => {
        setRecord(studentResponse.data);
        setClearance(clearanceResponse.data);
      })
      .catch((caught) => {
        if (controller.signal.aborted) {
          return;
        }
        if (axios.isAxiosError(caught) && caught.response?.status === 404) {
          setMissing(true);
          return;
        }
        setError(apiErrorMessage(caught, "Your student record could not be loaded."));
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  if (!user) {
    return null;
  }
  if (loading) {
    return <SkeletonLoader lines={4} />;
  }
  if (error) {
    return <EmptyState title="Dashboard unavailable" detail={error} />;
  }

  const offices = clearance?.offices ?? [];
  const completed = offices.filter((office) => office.status === "CLEARED").length;
  const onHold = offices.filter((office) => office.status === "HOLD").length;
  const pending = offices.filter((office) => office.status === "PENDING").length;
  const percent = offices.length === 0 ? 0 : Math.round((completed / offices.length) * 100);
  const history = clearance?.history ?? [];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold text-ink">Hello, {record?.full_name ?? user.full_name}!</h1>
        <p className="mt-1 text-sm text-muted">Here's your clearance progress.</p>
      </header>
      {clearance ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <DashboardCard
            label="Overall Clearance Status"
            value={clearance.overall_status}
            hint="Cleared only when every required office has signed off."
          />
          <DashboardCard label="Completed Offices" value={`${completed} of ${offices.length}`} hint="Offices that marked this record cleared." />
          <DashboardCard label="Pending Offices" value={String(pending)} hint="Offices that have not signed off yet." />
          <DashboardCard label="Offices on HOLD" value={String(onHold)} hint="An office hold blocks overall clearance." />
        </div>
      ) : null}
      {clearance ? <HoldComments offices={clearance.offices} /> : null}
      {missing ? (
        <EmptyState
          title="No linked student record"
          detail="An administrator can link this account to a student ID from the masterlist."
        />
      ) : null}
      {clearance ? (
        <div className="grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
          <section className="rounded-2xl border border-line bg-card p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold text-ink">Overall clearance</h2>
                <p className="mt-1 text-sm text-muted">{completed} of {offices.length} offices completed</p>
              </div>
              <StatusBadge status={clearance.overall_status} />
            </div>
            <p className="mt-5 text-3xl font-semibold text-ink">{percent}%</p>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-elevated" aria-hidden="true">
              <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
            </div>
            <button
              type="button"
              className="mt-5 rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-white"
              onClick={() => setDetailsOpen(true)}
            >
              View office clearance
            </button>
            <div className="mt-5 rounded-xl border border-line bg-elevated px-4 py-3 text-sm">
              {clearance.deadline ? (
                <p className="text-ink">
                  Clearance deadline: <strong>{clearance.deadline.deadline_date}</strong> ({clearance.deadline.name}).
                </p>
              ) : (
                <p className="text-muted">No clearance deadline has been configured by the administrator yet.</p>
              )}
              <p className="mt-1 text-muted">
                {clearance.overall_status === "CLEARED" ? (
                  <Link className="font-semibold text-primary" to="/clearance-slip">
                    Download clearance slip
                  </Link>
                ) : (
                  "The signed slip appears when every office has approved."
                )}
              </p>
            </div>
          </section>
          <section className="rounded-2xl border border-line bg-card p-5">
            <h2 className="text-lg font-semibold text-ink">Clearance progress</h2>
            <ClearanceProgressChart completed={completed} total={offices.length} />
          </section>
        </div>
      ) : (
        <EmptyState
          title="Clearance status"
          detail="Office results appear after this account is linked to a student record."
        />
      )}
      <div className="grid gap-4 xl:grid-cols-2">
        <section className="rounded-2xl border border-line bg-card p-5">
          <h2 className="text-lg font-semibold text-ink">Office clearance</h2>
          {offices.length === 0 ? (
            <p className="mt-4 text-sm text-muted">No office records are linked to this account.</p>
          ) : (
            <ul className="mt-4 space-y-2">
              {offices.map((office) => (
                <li key={office.id} className="rounded-xl border border-line bg-elevated px-4 py-3">
                  <div className="flex items-center justify-between gap-3">
                    <p className="font-medium text-ink">{office.office_name}</p>
                    <StatusBadge status={office.status} />
                  </div>
                  {office.status === "HOLD" && office.hold_reason ? (
                    <p className="mt-2 text-sm text-hold">What to do: {office.hold_reason}</p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className="rounded-2xl border border-line bg-card p-5">
          <h2 className="text-lg font-semibold text-ink">Recent clearance activity</h2>
          {history.length === 0 ? (
            <p className="mt-4 text-sm text-muted">No office has changed this clearance yet.</p>
          ) : (
            <ul className="mt-4 space-y-2">
              {history.slice(0, 6).map((event) => (
                <li key={event.id} className="rounded-xl border border-line bg-elevated px-4 py-3 text-sm">
                  <p className="font-medium text-ink">
                    {event.office_name}: {event.previous_status} to {event.new_status}
                  </p>
                  <p className="mt-1 text-muted">{new Date(event.created_at).toLocaleString()}</p>
                  {event.new_status === "HOLD" && event.hold_reason ? (
                    <p className="mt-1 text-hold">What to do: {event.hold_reason}</p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
      <section className="rounded-2xl border border-line bg-card p-5">
        <h2 className="text-lg font-semibold text-ink">Student information</h2>
        <dl className="mt-4 grid gap-3 sm:grid-cols-2">
          <InfoField icon={<UserRound size={16} />} label="Full name" value={record?.full_name ?? user.full_name} />
          <InfoField icon={<Hash size={16} />} label="Student ID" value={record?.student_id ?? "Not linked"} />
          <InfoField icon={<GraduationCap size={16} />} label="Program" value={record?.program ?? "Not linked"} />
          <InfoField icon={<CalendarDays size={16} />} label="Year level" value={record ? `Year ${record.year_level}` : "Not linked"} />
          <InfoField icon={<ShieldCheck size={16} />} label="Enrollment" value={record?.enrollment_status ?? "Not linked"} />
          <InfoField
            icon={<Database size={16} />}
            label="Record source"
            value={record ? (record.source === "REGISTRAR" ? "Registrar" : "Practice data") : "Not linked"}
          />
        </dl>
      </section>
      {detailsOpen ? <StudentClearanceModal source="me" onClose={() => setDetailsOpen(false)} /> : null}
    </div>
  );
}

function InfoField({ icon, label, value }: { icon: ReactNode; value: string; label: string }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-line bg-elevated px-4 py-3">
      <span className="mt-0.5 text-primary">{icon}</span>
      <div>
        <dt className="text-xs text-muted">{label}</dt>
        <dd className="mt-1 text-sm font-semibold text-ink">{value}</dd>
      </div>
    </div>
  );
}
