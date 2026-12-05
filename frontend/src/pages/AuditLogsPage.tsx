import { useEffect, useState } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { FilterDropdown } from "../components/FilterDropdown";
import { Pagination } from "../components/Pagination";
import { SearchInput } from "../components/SearchInput";
import { SkeletonLoader } from "../components/SkeletonLoader";
import api from "../services/api";
import { AUDIT_ACTION_LABELS } from "../types/audit";
import type { AuditEvent, AuditList } from "../types/audit";
import { apiErrorMessage } from "../utils/apiError";

function formatWhen(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

const columns: DataColumn<AuditEvent>[] = [
  {
    key: "when",
    header: "When",
    render: (row) => formatWhen(row.created_at),
  },
  {
    key: "action",
    header: "Action",
    render: (row) => AUDIT_ACTION_LABELS[row.action] ?? row.action,
  },
  {
    key: "actor",
    header: "Account",
    render: (row) => row.actor_username || "Unknown",
  },
  { key: "role", header: "Role", render: (row) => row.actor_role || "—" },
  { key: "target", header: "Target", render: (row) => row.target },
  { key: "detail", header: "Detail", render: (row) => row.detail },
];

export function AuditLogsPage() {
  const [action, setAction] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<AuditList | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    api
      .get<AuditList>("/api/audit-logs/", {
        signal: controller.signal,
        params: { action, search, page, page_size: 10 },
      })
      .then((response) => {
        setResult(response.data);
        setError("");
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "The audit log could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [action, search, page]);

  const pageCount = Math.max(1, Math.ceil((result?.count ?? 0) / 10));

  return (
    <div className="space-y-4">
      <div className="grid gap-3 md:grid-cols-2">
        <SearchInput
          value={search}
          placeholder="Search account or target"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
        <FilterDropdown
          label="Action"
          value={action}
          options={[
            { value: "", label: "All actions" },
            { value: "LOGIN", label: "Sign in" },
            { value: "LOGIN_FAILED", label: "Sign-in rejected" },
            { value: "LOGOUT", label: "Sign out" },
            { value: "CLEARANCE", label: "Clearance" },
            { value: "IMPORT", label: "Import" },
            { value: "REPORT", label: "Report" },
            { value: "SLIP", label: "Clearance slip" },
          ]}
          onChange={(value) => {
            setAction(value);
            setPage(1);
          }}
        />
      </div>

      {loading ? (
        <SkeletonLoader lines={5} />
      ) : error ? (
        <EmptyState title="Audit log unavailable" detail={error} />
      ) : result && result.results.length === 0 ? (
        <EmptyState
          title="No matching audit entries"
          detail="Sign-ins, clearance decisions, and finished imports are recorded here. Older activity from before this log was added is not listed."
        />
      ) : (
        <section className="rounded-2xl border border-line bg-card shadow-sm">
          <DataTable columns={columns} rows={result?.results ?? []} getRowKey={(row) => row.id} />
        </section>
      )}
      <Pagination page={page} pageCount={pageCount} onPageChange={setPage} />
    </div>
  );
}
