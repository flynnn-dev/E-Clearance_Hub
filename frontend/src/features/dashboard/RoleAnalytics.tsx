import { Building2, CircleCheck, CircleDashed, CirclePause, Percent, Users } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ClearanceDonutChart } from "../../components/charts/ClearanceDonutChart";
import { ClearanceTrendChart } from "../../components/charts/ClearanceTrendChart";
import { OfficeBarChart } from "../../components/charts/OfficeBarChart";
import { OfficeCompletionChart } from "../../components/charts/OfficeCompletionChart";
import { DashboardCard } from "../../components/DashboardCard";
import { EmptyState } from "../../components/EmptyState";
import { FilterDropdown } from "../../components/FilterDropdown";
import { Pagination } from "../../components/Pagination";
import { SearchInput } from "../../components/SearchInput";
import { SkeletonLoader } from "../../components/SkeletonLoader";
import { StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../auth/AuthProvider";
import api from "../../services/api";
import type { AnalyticsResponse } from "../../types/analytics";
import { apiErrorMessage } from "../../utils/apiError";

type Filters = {
  program: string;
  yearLevel: string;
  office: string;
  status: string;
  year: string;
  period: string;
  dateFrom: string;
  dateTo: string;
  grain: string;
  search: string;
  sort: string;
  page: number;
};

const emptyFilters: Filters = {
  program: "",
  yearLevel: "",
  office: "",
  status: "",
  year: "",
  period: "",
  dateFrom: "",
  dateTo: "",
  grain: "day",
  search: "",
  sort: "-created_at",
  page: 1,
};

function filenameFrom(header: string | undefined, format: string) {
  const match = /filename="([^"]+)"/.exec(header ?? "");
  return match?.[1] || `clearance-report.${format}`;
}

export function RoleAnalytics() {
  const { user } = useAuth();
  const isAdmin = user?.role === "ADMIN";
  const [filters, setFilters] = useState<Filters>(emptyFilters);
  const [appliedSearch, setAppliedSearch] = useState("");
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const timer = window.setTimeout(() => setAppliedSearch(filters.search.trim()), 300);
    return () => window.clearTimeout(timer);
  }, [filters.search]);

  useEffect(() => {
    if (!user) {
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    api
      .get<AnalyticsResponse>("/api/clearance/analytics/", {
        signal: controller.signal,
        params: {
          program: filters.program,
          year_level: filters.yearLevel,
          office: filters.office,
          status: filters.status,
          year: filters.year,
          period: filters.period,
          date_from: filters.dateFrom,
          date_to: filters.dateTo,
          grain: filters.grain,
          search: appliedSearch,
          sort: filters.sort,
          page: filters.page,
          page_size: 6,
        },
      })
      .then((response) => {
        setData(response.data);
        setError("");
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "The dashboard could not load."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [user, filters.program, filters.yearLevel, filters.office, filters.status, filters.year, filters.period, filters.dateFrom, filters.dateTo, filters.grain, filters.sort, filters.page, appliedSearch]);

  async function download(format: "csv" | "json" | "xml") {
    setNotice("");
    try {
      const response = await api.get<Blob>("/api/reports/clearance/", {
        params: { export: format, status: filters.status },
        responseType: "blob",
      });
      const filename = filenameFrom(response.headers["content-disposition"] as string | undefined, format);
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      URL.revokeObjectURL(url);
      setNotice(`Downloaded ${filename}.`);
    } catch (caught) {
      setError(apiErrorMessage(caught, "The report could not be downloaded."));
    }
  }

  if (!user) {
    return null;
  }
  if (loading && !data) {
    return <SkeletonLoader lines={6} />;
  }
  if (error && !data) {
    return <EmptyState title="Dashboard unavailable" detail={error} />;
  }
  if (!data) {
    return null;
  }

  const summary = data.summary;
  const clearancePath = isAdmin ? "/clearance" : "/office-clearance";
  const studentPath = isAdmin ? "/students" : "/student-records";
  const slices = [
    { status: "CLEARED" as const, count: summary.cleared },
    { status: "PENDING" as const, count: summary.pending },
    { status: "HOLD" as const, count: summary.hold },
  ];
  const pageCount = Math.max(1, Math.ceil(data.activities.count / data.activities.page_size));
  const set = (patch: Partial<Filters>) => setFilters((current) => ({ ...current, page: 1, ...patch }));

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">
            {isAdmin ? "Hello, Administrator!" : `Hello, ${user.full_name}!`}
          </h1>
          <p className="mt-1 text-sm text-muted">
            {isAdmin
              ? "Monitor clearance progress and institutional performance."
              : "Here's your office clearance overview."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {(["csv", "json", "xml"] as const).map((format) => (
            <button
              key={format}
              type="button"
              className="rounded-xl border border-line px-3 py-2 text-sm font-semibold hover:bg-elevated"
              onClick={() => void download(format)}
            >
              {format.toUpperCase()}
            </button>
          ))}
        </div>
      </header>
      {notice ? <p className="text-sm text-primary">{notice}</p> : null}
      {error ? <p className="text-sm text-hold">{error}</p> : null}
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <FilterDropdown
          label="Year"
          value={filters.year}
          options={[{ value: "", label: "All recorded years" }, ...data.filters.years.map((year) => ({ value: String(year), label: String(year) }))]}
          onChange={(year) => set({ year })}
        />
        <FilterDropdown
          label="Clearance period"
          value={filters.period}
          options={[{ value: "", label: "All periods" }, ...data.filters.periods.map((period) => ({ value: String(period.id), label: period.name }))]}
          onChange={(period) => set({ period })}
        />
        <FilterDropdown
          label="Program"
          value={filters.program}
          options={[{ value: "", label: "All programs" }, ...data.filters.programs.map((program) => ({ value: program, label: program }))]}
          onChange={(program) => set({ program })}
        />
        <FilterDropdown
          label="Year level"
          value={filters.yearLevel}
          options={[{ value: "", label: "All year levels" }, ...data.filters.year_levels.map((level) => ({ value: level, label: `Year ${level}` }))]}
          onChange={(yearLevel) => set({ yearLevel })}
        />
        {isAdmin ? (
          <FilterDropdown
            label="Office"
            value={filters.office}
            options={[
              { value: "", label: "All offices" },
              { value: "REGISTRAR", label: "Registrar" },
              { value: "LIBRARY", label: "Library" },
              { value: "ACCOUNTING", label: "Accounting" },
              { value: "STUDENT_AFFAIRS", label: "Student Affairs" },
            ]}
            onChange={(office) => set({ office })}
          />
        ) : null}
        <FilterDropdown
          label="Status"
          value={filters.status}
          options={[
            { value: "", label: "All statuses" },
            { value: "CLEARED", label: "Cleared" },
            { value: "PENDING", label: "Pending" },
            { value: "HOLD", label: "Hold" },
          ]}
          onChange={(status) => set({ status })}
        />
        <label className="block text-sm font-medium">
          From
          <input
            type="date"
            value={filters.dateFrom}
            className="mt-1 h-10 w-full rounded-lg border border-line bg-card px-3 text-sm font-normal outline-none focus:border-primary"
            onChange={(event) => set({ dateFrom: event.target.value })}
          />
        </label>
        <label className="block text-sm font-medium">
          To
          <input
            type="date"
            value={filters.dateTo}
            className="mt-1 h-10 w-full rounded-lg border border-line bg-card px-3 text-sm font-normal outline-none focus:border-primary"
            onChange={(event) => set({ dateTo: event.target.value })}
          />
        </label>
      </div>
      <button type="button" className="text-sm font-semibold text-primary" onClick={() => setFilters(emptyFilters)}>
        Reset filters
      </button>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <DashboardCard to={studentPath} label={isAdmin ? "Total Students" : "Total Students to Review"} value={String(summary.students)} hint="Students in the current filter." icon={<Users size={18} />} />
        <DashboardCard to={`${clearancePath}?status=CLEARED`} label={isAdmin ? "Fully Cleared" : "Cleared"} value={String(summary.cleared)} hint={isAdmin ? "Overall cleared means every office signed off." : "Cleared by your office."} icon={<CircleCheck size={18} />} />
        <DashboardCard to={`${clearancePath}?status=PENDING`} label={isAdmin ? "Pending Clearance" : "Pending"} value={String(summary.pending)} hint="Still waiting for a decision." icon={<CircleDashed size={18} />} />
        <DashboardCard to={`${clearancePath}?status=HOLD`} label="Students on HOLD" value={String(summary.hold)} hint="A saved hold reason is required." icon={<CirclePause size={18} />} />
        <DashboardCard to="/reports" label="Clearance Completion Rate" value={`${summary.completion_rate}%`} hint="Cleared students divided by the filtered total." icon={<Percent size={18} />} />
        {isAdmin ? (
          <DashboardCard to="/offices" label="Total Active Offices" value={String(summary.offices)} hint="Offices included in this view." icon={<Building2 size={18} />} />
        ) : null}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <section className="rounded-2xl border border-line bg-card p-5">
          <h2 className="text-base font-semibold">{isAdmin ? "Overall Clearance Distribution" : "Office Clearance Distribution"}</h2>
          {summary.students === 0 ? (
            <EmptyState title="No students" detail="Nothing matches these filters." />
          ) : (
            <>
              <ClearanceDonutChart slices={slices} centerLabel="Students" />
              <ul className="flex flex-wrap gap-3 text-xs text-muted">
                {slices.map((slice) => (
                  <li key={slice.status}>
                    {slice.status}: {slice.count}
                    {summary.students ? ` (${Math.round((slice.count / summary.students) * 100)}%)` : ""}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
        <section className="rounded-2xl border border-line bg-card p-5">
          <h2 className="text-base font-semibold">{isAdmin ? "Clearance Status by Office" : "Clearance Status Breakdown"}</h2>
          <OfficeBarChart offices={data.offices} />
        </section>
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <section className="rounded-2xl border border-line bg-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-semibold">{isAdmin ? "Clearance Completion Trends" : "Clearance Processing Trends"}</h2>
            <div className="flex gap-2">
              {[
                ["day", "Daily"],
                ["week", "Weekly"],
                ["month", "Monthly"],
              ].map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  className={`rounded-lg px-2 py-1 text-xs font-semibold ${filters.grain === value ? "bg-elevated text-primary" : "text-muted"}`}
                  onClick={() => set({ grain: value })}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
          <p className="mt-1 text-xs text-muted">Each point is a real sign-off. Dates with no cleared students are left out.</p>
          {data.trend.length === 0 ? (
            <EmptyState title="No trend yet" detail="No student has been marked cleared in this range." />
          ) : (
            <ClearanceTrendChart points={data.trend} />
          )}
        </section>
        <section className="rounded-2xl border border-line bg-card p-5">
          <h2 className="text-base font-semibold">Office Completion Rate</h2>
          <OfficeCompletionChart offices={data.offices} />
        </section>
      </div>
      <section className="rounded-2xl border border-line bg-card p-5">
        <h2 className="text-base font-semibold">Office Performance Summary</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[36rem] text-left text-sm">
            <thead className="text-muted">
              <tr>
                {["Office", "Total Records", "Cleared", "Pending", "HOLD", "Completion Rate"].map((header) => (
                  <th key={header} className="px-3 py-2 font-medium">{header}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.offices.map((office) => (
                <tr key={office.office_code} className="border-t border-line">
                  <td className="px-3 py-3">{office.office_name}</td>
                  <td className="px-3 py-3">{office.total}</td>
                  <td className="px-3 py-3">{office.cleared}</td>
                  <td className="px-3 py-3">{office.pending}</td>
                  <td className="px-3 py-3">{office.hold}</td>
                  <td className="px-3 py-3">{office.completion_rate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      {!isAdmin ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <AttentionList title="Students requiring attention" rows={data.attention.hold} />
          <AttentionList title="Pending review" rows={data.attention.pending} />
          <AttentionList title="Recently cleared" rows={data.attention.cleared} />
        </div>
      ) : null}
      <section className="rounded-2xl border border-line bg-card p-5">
        <h2 className="text-base font-semibold">Recent Clearance Activities</h2>
        <div className="mt-3 max-w-md">
          <SearchInput value={filters.search} placeholder="Search name or student ID" onChange={(search) => set({ search })} />
        </div>
        {data.activities.results.length === 0 ? (
          <EmptyState title="No activity" detail="Office sign-offs will appear here after a status changes." />
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[46rem] text-left text-sm">
              <thead className="text-muted">
                <tr>
                  <SortHeader label="Student ID" field="student_id" sort={filters.sort} onSort={(sort) => set({ sort })} />
                  <th className="px-3 py-2 font-medium">Name</th>
                  <SortHeader label="Office" field="office" sort={filters.sort} onSort={(sort) => set({ sort })} />
                  <th className="px-3 py-2 font-medium">Action</th>
                  <th className="px-3 py-2 font-medium">Previous</th>
                  <SortHeader label="Current" field="status" sort={filters.sort} onSort={(sort) => set({ sort })} />
                  <SortHeader label="When" field="created_at" sort={filters.sort} onSort={(sort) => set({ sort })} />
                </tr>
              </thead>
              <tbody>
                {data.activities.results.map((row) => (
                  <tr key={row.id} className="border-t border-line">
                    <td className="px-3 py-3">{row.student_id}</td>
                    <td className="px-3 py-3">{row.full_name}</td>
                    <td className="px-3 py-3">{row.office_name}</td>
                    <td className="px-3 py-3">{row.action}</td>
                    <td className="px-3 py-3"><StatusBadge status={row.previous_status} /></td>
                    <td className="px-3 py-3"><StatusBadge status={row.new_status} /></td>
                    <td className="px-3 py-3">{new Date(row.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="mt-4">
          <Pagination page={filters.page} pageCount={pageCount} onPageChange={(page) => setFilters((current) => ({ ...current, page }))} />
        </div>
      </section>
      <p className="text-sm">
        <Link className="font-semibold text-primary" to={clearancePath}>Open the clearance register</Link>
      </p>
    </div>
  );
}

function AttentionList({ title, rows }: { title: string; rows: AnalyticsResponse["attention"]["hold"] }) {
  return (
    <section className="rounded-2xl border border-line bg-card p-5">
      <h2 className="text-base font-semibold">{title}</h2>
      {rows.length === 0 ? (
        <p className="mt-3 text-sm text-muted">None in this filter.</p>
      ) : (
        <ul className="mt-3 space-y-2 text-sm">
          {rows.map((row) => (
            <li key={`${row.student_id}-${row.office_name}`} className="rounded-xl bg-elevated px-3 py-2">
              <p className="font-medium">{row.full_name}</p>
              <p className="text-muted">{row.student_id} · {row.office_name} · {row.status}</p>
              {row.hold_reason ? <p className="text-hold">{row.hold_reason}</p> : null}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function SortHeader({
  label,
  field,
  sort,
  onSort,
}: {
  label: string;
  field: string;
  sort: string;
  onSort: (sort: string) => void;
}) {
  const active = sort === field || sort === `-${field}`;
  const next = sort === field ? `-${field}` : field;
  return (
    <th className="px-3 py-2 font-medium">
      <button type="button" className={active ? "text-primary" : ""} onClick={() => onSort(next)}>
        {label}
      </button>
    </th>
  );
}
