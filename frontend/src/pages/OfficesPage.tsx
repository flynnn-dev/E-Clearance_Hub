import { useEffect, useMemo, useState } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { SearchInput } from "../components/SearchInput";
import { SkeletonLoader } from "../components/SkeletonLoader";
import api from "../services/api";
import type { Office } from "../types/auth";
import { apiErrorMessage } from "../utils/apiError";

const columns: DataColumn<Office>[] = [
  { key: "name", header: "Office", render: (row) => row.office_name },
  { key: "code", header: "Code", render: (row) => row.office_code },
  { key: "description", header: "Responsibility", render: (row) => row.description },
  {
    key: "staff",
    header: "Staff accounts",
    render: (row) =>
      row.staff && row.staff.length > 0
        ? row.staff.map((member) => member.full_name).join(", ")
        : "No staff account yet",
  },
];

export function OfficesPage() {
  const [offices, setOffices] = useState<Office[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    api
      .get<Office[]>("/api/offices/", { signal: controller.signal })
      .then((response) => setOffices(response.data))
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "Offices could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) {
      return offices;
    }
    return offices.filter((office) =>
      `${office.office_name} ${office.office_code} ${office.description}`
        .toLowerCase()
        .includes(needle),
    );
  }, [offices, query]);

  if (loading) {
    return <SkeletonLoader lines={4} />;
  }
  if (error) {
    return <EmptyState title="Office management unavailable" detail={error} />;
  }

  return (
    <div className="space-y-4">
      <div className="max-w-md">
        <SearchInput
          value={query}
          placeholder="Search offices"
          onChange={setQuery}
        />
      </div>
      <section className="rounded-2xl border border-line bg-card shadow-sm">
        {visible.length === 0 ? (
          <EmptyState title="No matching offices" detail="Try the office name or code." />
        ) : (
          <DataTable columns={columns} rows={visible} getRowKey={(row) => row.id} />
        )}
      </section>
    </div>
  );
}
