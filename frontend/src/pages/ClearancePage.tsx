import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ConfirmationDialog } from "../components/ConfirmationDialog";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { fieldClass } from "../components/FormInput";
import { FilterDropdown } from "../components/FilterDropdown";
import { Modal } from "../components/Modal";
import { Notification } from "../components/Notification";
import { Pagination } from "../components/Pagination";
import { SearchInput } from "../components/SearchInput";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { SlipCheck } from "../components/SlipCheck";
import { StudentClearanceModal } from "../components/StudentClearanceModal";
import { StatusBadge } from "../components/StatusBadge";
import type { ClearanceStatus } from "../components/StatusBadge";
import { useAuth } from "../features/auth/AuthProvider";
import api from "../services/api";
import type { ClearanceList, ClearanceStudent, ClearanceSummary, StudentAffairsEntry } from "../types/clearance";
import { apiErrorMessage } from "../utils/apiError";

const emptySummary: ClearanceSummary = { cleared: 0, hold: 0, pending: 0 };

function formatWhen(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString();
}

export function ClearancePage() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const isAdmin = user?.role === "ADMIN";
  const canManualAffairs = isAdmin || user?.office?.office_code === "STUDENT_AFFAIRS";
  const [query, setQuery] = useState("");
  const [appliedQuery, setAppliedQuery] = useState("");
  const initialStatus = params.get("status") ?? "";
  const [status, setStatus] = useState(
    initialStatus === "CLEARED" || initialStatus === "HOLD" || initialStatus === "PENDING" ? initialStatus : "",
  );
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<ClearanceList | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [reloadTick, setReloadTick] = useState(0);
  const [selected, setSelected] = useState<ClearanceStudent | null>(null);
  const [officeId, setOfficeId] = useState(0);
  const [nextStatus, setNextStatus] = useState<ClearanceStatus>("CLEARED");
  const [reason, setReason] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [detailId, setDetailId] = useState<number | null>(null);
  const [historyFor, setHistoryFor] = useState<ClearanceStudent | null>(null);
  const [historyError, setHistoryError] = useState("");
  const [affairsOpen, setAffairsOpen] = useState(false);
  const [affairsStudentId, setAffairsStudentId] = useState("");
  const [affairsType, setAffairsType] = useState("Unreturned equipment");
  const [affairsDesc, setAffairsDesc] = useState("");
  const [affairsStatus, setAffairsStatus] = useState<ClearanceStatus>("HOLD");
  const [affairsError, setAffairsError] = useState("");
  const [affairsSaving, setAffairsSaving] = useState(false);
  const [affairsEntries, setAffairsEntries] = useState<StudentAffairsEntry[]>([]);

  useEffect(() => {
    const next = params.get("status") ?? "";
    setStatus(next === "CLEARED" || next === "HOLD" || next === "PENDING" ? next : "");
    setPage(1);
  }, [params]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setAppliedQuery(query.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    api
      .get<ClearanceList>("/api/clearance/", {
        signal: controller.signal,
        params: { search: appliedQuery, status, page, page_size: 5 },
      })
      .then((response) => {
        setResult(response.data);
        setError("");
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "Clearance records could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [appliedQuery, status, page, reloadTick]);

  useEffect(() => {
    if (!canManualAffairs) {
      return;
    }
    const controller = new AbortController();
    api
      .get<{ results: StudentAffairsEntry[] }>("/api/clearance/student-affairs/", {
        signal: controller.signal,
        params: { page: 1, page_size: 5 },
      })
      .then((response) => setAffairsEntries(response.data.results))
      .catch(() => {
        if (!controller.signal.aborted) {
          setAffairsEntries([]);
        }
      });
    return () => controller.abort();
  }, [canManualAffairs, reloadTick]);

  function openDecision(row: ClearanceStudent) {
    const office = row.offices[0];
    setSelected(row);
    setOfficeId(office?.id ?? 0);
    setNextStatus(office?.status ?? "PENDING");
    setReason(office?.hold_reason ?? "");
    setFormError("");
    setConfirming(false);
  }

  async function openHistory(row: ClearanceStudent) {
    setHistoryError("");
    setHistoryFor(row);
    try {
      const response = await api.get<ClearanceStudent>(`/api/clearance/students/${row.student.id}/`);
      setHistoryFor(response.data);
    } catch (caught) {
      setHistoryError(apiErrorMessage(caught, "Clearance history could not be loaded."));
    }
  }

  async function saveDecision() {
    if (!selected || officeId === 0) {
      return;
    }
    setSaving(true);
    setFormError("");
    try {
      await api.patch(`/api/clearance/offices/${officeId}/`, {
        status: nextStatus,
        hold_reason: nextStatus === "HOLD" ? reason.trim() : "",
      });
      setSelected(null);
      setConfirming(false);
      setNotice("Clearance decision saved. The overall status was recalculated.");
      setReloadTick((value) => value + 1);
    } catch (caught) {
      setFormError(apiErrorMessage(caught, "The clearance decision could not be saved."));
      setConfirming(false);
    } finally {
      setSaving(false);
    }
  }

  async function saveStudentAffairs(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAffairsSaving(true);
    setAffairsError("");
    try {
      await api.post("/api/clearance/student-affairs/", {
        student_id: affairsStudentId.trim(),
        requirement_type: affairsType.trim(),
        description: affairsDesc.trim(),
        status: affairsStatus,
      });
      setAffairsOpen(false);
      setAffairsStudentId("");
      setAffairsDesc("");
      setNotice("Student Affairs entry saved and overall clearance recalculated.");
      setReloadTick((value) => value + 1);
    } catch (caught) {
      setAffairsError(apiErrorMessage(caught, "Student Affairs entry could not be saved."));
    } finally {
      setAffairsSaving(false);
    }
  }

  const summary = result?.summary ?? emptySummary;
  const pageCount = Math.max(1, Math.ceil((result?.count ?? 0) / 5));
  const officeColumn: DataColumn<ClearanceStudent> | null = isAdmin
    ? null
    : {
        key: "office",
        header: user?.office?.office_name ?? "This office",
        render: (row) => <StatusBadge status={row.offices[0]?.status ?? "PENDING"} />,
      };
  const columns: DataColumn<ClearanceStudent>[] = [
    { key: "id", header: "Student ID", render: (row) => row.student.student_id },
    { key: "name", header: "Name", render: (row) => row.student.full_name },
    { key: "program", header: "Program", render: (row) => row.student.program },
    { key: "year", header: "Year", render: (row) => `Year ${row.student.year_level}` },
    ...(officeColumn ? [officeColumn] : []),
    { key: "overall", header: "Overall", render: (row) => <StatusBadge status={row.overall_status} /> },
    {
      key: "actions",
      header: "Actions",
      render: (row) => (
        <div className="flex gap-3">
          <button
            type="button"
            className="font-semibold text-primary"
            onClick={(event) => {
              event.stopPropagation();
              openDecision(row);
            }}
          >
            Update
          </button>
          <button
            type="button"
            className="font-semibold text-primary"
            onClick={(event) => {
              event.stopPropagation();
              void openHistory(row);
            }}
          >
            History
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <p className="max-w-3xl text-sm leading-6 text-muted">
        Select a student row, name, or overall status to see each office. A student is cleared only
        when Registrar, Library, Accounting, and Student Affairs have all approved. One hold makes
        the overall status HOLD.
      </p>
      {canManualAffairs ? (
        <div>
          <button
            type="button"
            className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white"
            onClick={() => {
              setAffairsError("");
              setAffairsOpen(true);
            }}
          >
            Record Student Affairs entry
          </button>
        </div>
      ) : null}
      {notice ? <Notification title="Saved" message={notice} onClose={() => setNotice("")} /> : null}
      <p className="text-sm text-ink">
        {summary.cleared} cleared, {summary.hold} on hold, {summary.pending} pending
        {isAdmin ? " overall." : " in this office."}
      </p>
      <div className="grid gap-3 lg:grid-cols-2">
        <SearchInput
          value={query}
          placeholder="Search name or student ID"
          onChange={setQuery}
        />
        <FilterDropdown
          label="Status"
          value={status}
          options={[
            { value: "", label: isAdmin ? "All overall statuses" : "All office statuses" },
            { value: "CLEARED", label: "Cleared" },
            { value: "HOLD", label: "Hold" },
            { value: "PENDING", label: "Pending" },
          ]}
          onChange={(value) => {
            setStatus(value);
            setPage(1);
          }}
        />
      </div>
      {loading ? (
        <SkeletonLoader lines={5} />
      ) : error ? (
        <EmptyState title="Clearance unavailable" detail={error} />
      ) : result && result.results.length === 0 ? (
        <EmptyState title="No matching clearance records" detail="Try another name, ID, or status." />
      ) : (
        <section className="rounded-2xl border border-line bg-card shadow-sm">
          <DataTable
            columns={columns}
            rows={result?.results ?? []}
            getRowKey={(row) => row.student.id}
            onRowClick={(row) => setDetailId(row.student.id)}
          />
        </section>
      )}
      <Pagination page={page} pageCount={pageCount} onPageChange={setPage} />
      <SlipCheck />
      {detailId !== null ? (
        <StudentClearanceModal
          studentPk={detailId}
          onClose={() => setDetailId(null)}
          onUpdate={(row) => {
            setDetailId(null);
            openDecision(row);
          }}
        />
      ) : null}

      {canManualAffairs && affairsEntries.length > 0 ? (
        <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
          <h2 className="text-base font-semibold">Recent Student Affairs manual entries</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {affairsEntries.map((item) => (
              <li key={item.id} className="flex min-h-14 items-center justify-between gap-4 border-t border-line px-1 py-3 first:border-t-0">
                <div>
                  <span className="font-medium">{item.student_id}</span> · {item.requirement_type}: {item.description}
                </div>
                <StatusBadge status={item.status} />
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {affairsOpen ? (
        <Modal title="Student Affairs manual entry" onClose={() => setAffairsOpen(false)}>
          <form className="grid gap-4" onSubmit={(event) => void saveStudentAffairs(event)}>
            <label className="block text-sm font-medium" htmlFor="sa-student-id">
              Student ID
              <input
                id="sa-student-id"
                className={fieldClass}
                value={affairsStudentId}
                onChange={(event) => setAffairsStudentId(event.target.value)}
                placeholder="Example: 2026-0001"
              />
            </label>
            <label className="block text-sm font-medium" htmlFor="sa-type">
              Requirement type
              <input
                id="sa-type"
                className={fieldClass}
                value={affairsType}
                onChange={(event) => setAffairsType(event.target.value)}
                placeholder="Example: Unreturned equipment"
              />
            </label>
            <label className="block text-sm font-medium" htmlFor="sa-desc">
              Description
              <textarea
                id="sa-desc"
                className={fieldClass}
                rows={3}
                value={affairsDesc}
                onChange={(event) => setAffairsDesc(event.target.value)}
                placeholder="Example: Organization clearance pending"
              />
              {affairsStatus === "HOLD" ? (
                <span className="mt-1 block text-xs font-normal leading-5 text-muted">
                  On a hold, the student sees this description as what they need to do.
                </span>
              ) : null}
            </label>
            <label className="block text-sm font-medium" htmlFor="sa-status">
              Clearance status
              <select
                id="sa-status"
                className={fieldClass}
                value={affairsStatus}
                onChange={(event) => setAffairsStatus(event.target.value as ClearanceStatus)}
              >
                <option value="HOLD">HOLD</option>
                <option value="CLEARED">CLEARED</option>
                <option value="PENDING">PENDING</option>
              </select>
            </label>
            {affairsError ? (
              <p className="text-sm font-medium text-hold" role="alert">
                {affairsError}
              </p>
            ) : null}
            <button
              type="submit"
              disabled={affairsSaving}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            >
              {affairsSaving ? "Saving..." : "Save Student Affairs record"}
            </button>
          </form>
        </Modal>
      ) : null}

      {selected ? (
        <Modal title={`Update ${selected.student.student_id}`} onClose={() => setSelected(null)}>
          <form
            className="grid gap-4"
            onSubmit={(event) => {
              event.preventDefault();
              if (nextStatus === "HOLD" && reason.trim().length < 3) {
                setFormError("Write a comment of at least 3 characters so the student knows what to do.");
                return;
              }
              setConfirming(true);
            }}
          >
            <label className="block text-sm font-medium" htmlFor="clearance-office">
              Office
              <select
                id="clearance-office"
                className={fieldClass}
                value={officeId}
                disabled={!isAdmin}
                onChange={(event) => {
                  const nextId = Number(event.target.value);
                  const office = selected.offices.find((item) => item.id === nextId);
                  setOfficeId(nextId);
                  setNextStatus(office?.status ?? "PENDING");
                  setReason(office?.hold_reason ?? "");
                }}
              >
                {selected.offices.map((office) => (
                  <option key={office.id} value={office.id}>
                    {office.office_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-medium" htmlFor="clearance-status">
              Status
              <select
                id="clearance-status"
                className={fieldClass}
                value={nextStatus}
                onChange={(event) => setNextStatus(event.target.value as ClearanceStatus)}
              >
                <option value="CLEARED">CLEARED</option>
                <option value="HOLD">HOLD</option>
                <option value="PENDING">PENDING</option>
              </select>
            </label>
            {nextStatus === "HOLD" ? (
              <label className="block text-sm font-medium" htmlFor="hold-reason">
                Comment for the student
                <textarea
                  id="hold-reason"
                  className={fieldClass}
                  rows={3}
                  value={reason}
                  onChange={(event) => setReason(event.target.value)}
                  placeholder="Example: Return the borrowed books to the library desk."
                />
                <span className="mt-1 block text-xs font-normal leading-5 text-muted">
                  The student sees this on the dashboard and My Clearance.
                </span>
              </label>
            ) : null}
            {formError ? (
              <p className="text-sm font-medium text-hold" role="alert">
                {formError}
              </p>
            ) : null}
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            >
              {saving ? "Saving" : "Save decision"}
            </button>
          </form>
        </Modal>
      ) : null}

      {confirming && selected ? (
        <ConfirmationDialog
          title="Save this clearance decision?"
          message={
            nextStatus === "HOLD"
              ? "The student will see this comment and must finish it before the office can clear them."
              : "The overall status will be recalculated from all four offices."
          }
          confirmLabel="Save decision"
          onConfirm={() => void saveDecision()}
          onCancel={() => setConfirming(false)}
        />
      ) : null}

      {historyFor ? (
        <Modal title={`History for ${historyFor.student.student_id}`} onClose={() => setHistoryFor(null)}>
          {historyError ? (
            <p className="text-sm font-medium text-hold">{historyError}</p>
          ) : historyFor.history && historyFor.history.length > 0 ? (
            <ul className="space-y-3 text-sm">
              {historyFor.history.map((event) => (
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
            <p className="text-sm text-muted">No decision has been recorded for this view yet.</p>
          )}
        </Modal>
      ) : null}
    </div>
  );
}
