import { useEffect, useState } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { FilterDropdown } from "../components/FilterDropdown";
import { Notification } from "../components/Notification";
import { Pagination } from "../components/Pagination";
import { SearchInput } from "../components/SearchInput";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { useAuth } from "../features/auth/AuthProvider";
import api from "../services/api";
import type { StudentFilters, StudentListResponse, StudentRecord } from "../types/student";
import { apiErrorMessage } from "../utils/apiError";

const columns: DataColumn<StudentRecord>[] = [
  { key: "id", header: "Student ID", render: (row) => row.student_id },
  { key: "name", header: "Name", render: (row) => row.full_name },
  { key: "program", header: "Program", render: (row) => row.program },
  { key: "year", header: "Year", render: (row) => `Year ${row.year_level}` },
  { key: "status", header: "Enrollment", render: (row) => row.enrollment_status },
  {
    key: "source",
    header: "Source",
    render: (row) => (row.source === "REGISTRAR" ? "Registrar" : "Practice data"),
  },
];

export function StudentsPage() {
  const { user } = useAuth();
  const [filters, setFilters] = useState<StudentFilters>({
    programs: [],
    year_levels: [],
    enrollment_statuses: [],
  });
  const [query, setQuery] = useState("");
  const [appliedQuery, setAppliedQuery] = useState("");
  const [program, setProgram] = useState("");
  const [yearLevel, setYearLevel] = useState("");
  const [enrollment, setEnrollment] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<StudentListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [syncMessage, setSyncMessage] = useState("");
  const [syncError, setSyncError] = useState("");
  const [syncing, setSyncing] = useState(false);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setAppliedQuery(query.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    const controller = new AbortController();
    api
      .get<StudentFilters>("/api/students/filters/", { signal: controller.signal })
      .then((response) => setFilters(response.data))
      .catch(() => {
        if (!controller.signal.aborted) {
          setFilters({ programs: [], year_levels: [], enrollment_statuses: [] });
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    api
      .get<StudentListResponse>("/api/students/", {
        signal: controller.signal,
        params: {
          search: appliedQuery,
          program,
          year_level: yearLevel,
          enrollment_status: enrollment,
          page,
          page_size: 5,
        },
      })
      .then((response) => {
        setResult(response.data);
        setError("");
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "The student list could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [appliedQuery, program, yearLevel, enrollment, page, reloadTick]);

  async function syncRegistrar() {
    setSyncing(true);
    setSyncError("");
    setSyncMessage("");
    try {
      const response = await api.post<{ created: number; updated: number; rejected: unknown[] }>(
        "/api/students/sync/",
      );
      setSyncMessage(
        `Registrar sync finished. Created ${response.data.created}, updated ${response.data.updated}.`,
      );
      setPage(1);
      setReloadTick((value) => value + 1);
    } catch (caught) {
      setSyncError(apiErrorMessage(caught, "Registrar sync did not run."));
    } finally {
      setSyncing(false);
    }
  }

  const pageCount = Math.max(1, Math.ceil((result?.count ?? 0) / 5));

  return (
    <div className="space-y-4">
      <p className="max-w-3xl text-sm leading-6 text-muted">
        Practice rows are synthetic and labeled. Official rows appear only after the
        starter-kit Registrar URL and API key are saved in the backend environment.
        Student ID, name, program, and enrollment status cannot be edited here.
      </p>
      {syncMessage ? (
        <Notification title="Registrar sync" message={syncMessage} onClose={() => setSyncMessage("")} />
      ) : null}
      {syncError ? (
        <Notification title="Registrar sync" message={syncError} onClose={() => setSyncError("")} />
      ) : null}
      <div className="grid gap-3 lg:grid-cols-4">
        <SearchInput value={query} placeholder="Search name, ID, or program" onChange={setQuery} />
        <FilterDropdown
          label="Program"
          value={program}
          options={[{ value: "", label: "All programs" }, ...filters.programs.map((item) => ({ value: item, label: item }))]}
          onChange={(value) => {
            setProgram(value);
            setPage(1);
          }}
        />
        <FilterDropdown
          label="Year level"
          value={yearLevel}
          options={[
            { value: "", label: "All years" },
            ...filters.year_levels.map((item) => ({ value: item, label: `Year ${item}` })),
          ]}
          onChange={(value) => {
            setYearLevel(value);
            setPage(1);
          }}
        />
        <FilterDropdown
          label="Enrollment"
          value={enrollment}
          options={[
            { value: "", label: "All statuses" },
            ...filters.enrollment_statuses.map((item) => ({ value: item, label: item })),
          ]}
          onChange={(value) => {
            setEnrollment(value);
            setPage(1);
          }}
        />
      </div>
      {user?.role === "ADMIN" ? (
        <button
          type="button"
          className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
          disabled={syncing}
          onClick={() => void syncRegistrar()}
        >
          {syncing ? "Syncing" : "Sync from Registrar"}
        </button>
      ) : null}
      {loading ? (
        <SkeletonLoader lines={5} />
      ) : error ? (
        <EmptyState title="Student list unavailable" detail={error} />
      ) : result && result.results.length === 0 ? (
        <EmptyState title="No matching students" detail="Try another name, program, or year level." />
      ) : (
        <section className="rounded-2xl border border-line bg-card shadow-sm">
          <DataTable columns={columns} rows={result?.results ?? []} getRowKey={(row) => row.id} />
        </section>
      )}
      <Pagination page={page} pageCount={pageCount} onPageChange={setPage} />
    </div>
  );
}
