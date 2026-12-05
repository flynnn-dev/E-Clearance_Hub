import { useEffect, useState } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { FilterDropdown } from "../components/FilterDropdown";
import { Pagination } from "../components/Pagination";
import { SearchInput } from "../components/SearchInput";
import { SkeletonLoader } from "../components/SkeletonLoader";
import api from "../services/api";
import type { RejectedRecordItem, RejectedRecordsResponse } from "../types/imports";
import { apiErrorMessage } from "../utils/apiError";

function formatWhen(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

const columns: DataColumn<RejectedRecordItem>[] = [
  { key: "file", header: "Source file", render: (row) => row.source_file },
  { key: "source", header: "Source", render: (row) => row.source_type },
  { key: "reason", header: "Rejection reason", render: (row) => row.rejection_reason },
  {
    key: "data",
    header: "Original record",
    render: (row) => <code className="text-xs break-all">{row.record_data}</code>,
  },
  { key: "when", header: "Timestamp", render: (row) => formatWhen(row.created_at) },
];

export function RejectedRecordsPage() {
  const [sourceType, setSourceType] = useState("");
  const [fileQuery, setFileQuery] = useState("");
  const [appliedFile, setAppliedFile] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<RejectedRecordsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setAppliedFile(fileQuery.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [fileQuery]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    api
      .get<RejectedRecordsResponse>("/api/imports/rejected/", {
        signal: controller.signal,
        params: {
          source_type: sourceType,
          source_file: appliedFile,
          page,
          page_size: 10,
        },
      })
      .then((response) => {
        setResult(response.data);
        setError("");
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "Rejected records could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [sourceType, appliedFile, page]);

  const pageCount = Math.max(1, Math.ceil((result?.count ?? 0) / 10));

  return (
    <div className="space-y-4">
      <div className="grid gap-3 md:grid-cols-2">
        <SearchInput
          value={fileQuery}
          placeholder="Filter by source filename"
          onChange={setFileQuery}
        />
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
      </div>

      {loading ? (
        <SkeletonLoader lines={5} />
      ) : error ? (
        <EmptyState title="Rejected records unavailable" detail={error} />
      ) : result && result.results.length === 0 ? (
        <EmptyState
          title="No rejected records"
          detail="Invalid, duplicate, or unknown-student rows from imports are logged here."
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
