import { useEffect, useState } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { FilterDropdown } from "../components/FilterDropdown";
import { Pagination } from "../components/Pagination";
import { SkeletonLoader } from "../components/SkeletonLoader";
import api from "../services/api";
import type { ImportHistoryResponse, ImportLogItem } from "../types/imports";
import { apiErrorMessage } from "../utils/apiError";

function formatWhen(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

const columns: DataColumn<ImportLogItem>[] = [
  { key: "file", header: "File", render: (row) => row.file_name },
  { key: "source", header: "Source", render: (row) => row.source_type },
  { key: "status", header: "Status", render: (row) => row.status },
  { key: "processed", header: "Valid", render: (row) => String(row.processed_records) },
  { key: "rejected", header: "Rejected", render: (row) => String(row.rejected_records) },
  { key: "by", header: "Triggered by", render: (row) => row.uploaded_by || "Automation" },
  { key: "when", header: "Timestamp", render: (row) => formatWhen(row.processed_at) },
];

export function ImportHistoryPage() {
  const [sourceType, setSourceType] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<ImportHistoryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    api
      .get<ImportHistoryResponse>("/api/imports/", {
        signal: controller.signal,
        params: { source_type: sourceType, status, page, page_size: 10 },
      })
      .then((response) => {
        setResult(response.data);
        setError("");
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "Import history could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [sourceType, status, page]);

  const pageCount = Math.max(1, Math.ceil((result?.count ?? 0) / 10));

  return (
    <div className="space-y-4">
      <div className="grid gap-3 md:grid-cols-2">
        <FilterDropdown
          label="Source"
          value={sourceType}
          options={[
            { value: "", label: "All sources" },
            { value: "LIBRARY_XML", label: "Library XML" },
            { value: "ACCOUNTING_CSV", label: "Accounting CSV" },
            { value: "REGISTRAR_API", label: "Registrar API" },
          ]}
          onChange={(value) => {
            setSourceType(value);
            setPage(1);
          }}
        />
        <FilterDropdown
          label="Status"
          value={status}
          options={[
            { value: "", label: "All statuses" },
            { value: "SUCCESS", label: "Success" },
            { value: "PARTIAL", label: "Partial" },
            { value: "REJECTED", label: "Rejected" },
            { value: "FAILED", label: "Failed" },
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
        <EmptyState title="Import history unavailable" detail={error} />
      ) : result && result.results.length === 0 ? (
        <EmptyState title="No matching import logs" detail="Run an import to see history entries here." />
      ) : (
        <section className="rounded-2xl border border-line bg-card shadow-sm">
          <DataTable columns={columns} rows={result?.results ?? []} getRowKey={(row) => row.id} />
        </section>
      )}
      <Pagination page={page} pageCount={pageCount} onPageChange={setPage} />
    </div>
  );
}
