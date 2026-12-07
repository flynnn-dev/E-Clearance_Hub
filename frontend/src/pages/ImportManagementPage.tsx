import axios from "axios";
import { FolderInput } from "lucide-react";
import { useEffect, useState } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { FilterDropdown } from "../components/FilterDropdown";
import { Notification } from "../components/Notification";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { useAuth } from "../features/auth/AuthProvider";
import api from "../services/api";
import type {
  ImportHistoryResponse,
  ImportLogItem,
  ImportRunResponse,
  ImportSourceType,
  RejectedRecordItem,
} from "../types/imports";
import { apiErrorMessage } from "../utils/apiError";

function formatWhen(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

const logColumns: DataColumn<ImportLogItem>[] = [
  { key: "file", header: "File", render: (row) => row.file_name },
  { key: "source", header: "Source", render: (row) => row.source_type },
  { key: "status", header: "Status", render: (row) => row.status },
  { key: "processed", header: "Processed", render: (row) => String(row.processed_records) },
  { key: "rejected", header: "Rejected", render: (row) => String(row.rejected_records) },
  { key: "when", header: "Processed at", render: (row) => formatWhen(row.processed_at) },
];

const rejectColumns: DataColumn<RejectedRecordItem>[] = [
  { key: "file", header: "File", render: (row) => row.source_file },
  { key: "reason", header: "Reason", render: (row) => row.rejection_reason },
  {
    key: "data",
    header: "Original data",
    render: (row) => <code className="text-xs break-all">{row.record_data}</code>,
  },
];

export function ImportManagementPage() {
  const { user } = useAuth();
  const officeCode = user?.office?.office_code;
  const isAdmin = user?.role === "ADMIN";
  const canUpload = isAdmin || officeCode === "LIBRARY" || officeCode === "ACCOUNTING";

  const defaultSource: ImportSourceType =
    officeCode === "ACCOUNTING" ? "ACCOUNTING_CSV" : "LIBRARY_XML";

  const [sourceType, setSourceType] = useState<ImportSourceType>(defaultSource);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [lastRun, setLastRun] = useState<ImportRunResponse | null>(null);
  const [history, setHistory] = useState<ImportLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    setSourceType(officeCode === "ACCOUNTING" ? "ACCOUNTING_CSV" : "LIBRARY_XML");
  }, [officeCode]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    api
      .get<ImportHistoryResponse>("/api/imports/", {
        signal: controller.signal,
        params: { page: 1, page_size: 8 },
      })
      .then((response) => setHistory(response.data.results))
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "Import records could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [reloadTick]);

  async function handleUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) {
      setError("Choose an XML or CSV file first.");
      return;
    }

    setUploading(true);
    setError("");
    setNotice("");
    const body = new FormData();
    body.append("source_type", sourceType);
    body.append("file", selectedFile);

    try {
      const response = await api.post<ImportRunResponse>("/api/imports/run/", body, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setLastRun(response.data);
      setNotice(
        `Processed ${response.data.import_log.processed_records} valid record(s), rejected ${response.data.import_log.rejected_records}.`,
      );
      setSelectedFile(null);
      setReloadTick((value) => value + 1);
    } catch (caught) {
      if (axios.isAxiosError(caught) && caught.response?.data?.import_log) {
        setLastRun(caught.response.data as ImportRunResponse);
      }
      setError(apiErrorMessage(caught, "Import failed."));
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-6">
      {notice ? <Notification title="Import complete" message={notice} onClose={() => setNotice("")} /> : null}
      {error ? <Notification title="Import error" message={error} onClose={() => setError("")} /> : null}

      {canUpload ? (
        <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold">Import office records</h2>
              <p className="mt-1 text-sm text-muted">
                Upload Library XML or Accounting CSV files. Every row is matched against the
                student masterlist and invalid rows are logged in Rejected Records.
              </p>
            </div>
            <FolderInput size={20} className="shrink-0 text-primary" aria-hidden="true" />
          </div>

          <form className="mt-5 grid gap-4 md:grid-cols-2" onSubmit={(event) => void handleUpload(event)}>
            {isAdmin ? (
              <FilterDropdown
                label="Data source"
                value={sourceType}
                options={[
                  { value: "LIBRARY_XML", label: "Library XML (.xml)" },
                  { value: "ACCOUNTING_CSV", label: "Accounting CSV (.csv)" },
                ]}
                onChange={(value) => setSourceType(value as ImportSourceType)}
              />
            ) : (
              <div>
                <p className="text-sm font-medium text-ink">Assigned office format</p>
                <p className="mt-1 flex h-10 items-center rounded-lg border border-line bg-primary-pale px-3 text-sm font-normal text-ink">
                  {sourceType === "LIBRARY_XML" ? "Library XML (.xml)" : "Accounting CSV (.csv)"}
                </p>
              </div>
            )}

            <label className="block text-sm font-medium text-ink" htmlFor="import-file">
              Import file
              <input
                id="import-file"
                type="file"
                accept={sourceType === "LIBRARY_XML" ? ".xml,text/xml" : ".csv,text/csv"}
                className="mt-1 block w-full rounded-lg border border-line bg-card px-3 py-1.5 text-sm text-ink"
                onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
              />
            </label>

            <div className="md:col-span-2">
              <button
                type="submit"
                disabled={uploading}
                className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
              >
                {uploading ? "Processing..." : "Validate and import file"}
              </button>
            </div>
          </form>
        </section>
      ) : (
        <EmptyState
          title="Manual office entry"
          detail="Student Affairs records are entered manually on the Clearance page rather than via XML/CSV import."
        />
      )}

      {lastRun && lastRun.rejected.length > 0 ? (
        <section className="space-y-3 rounded-2xl border border-line bg-card p-5 shadow-sm">
          <h2 className="text-base font-semibold">Rejected rows from {lastRun.import_log.file_name}</h2>
          <DataTable columns={rejectColumns} rows={lastRun.rejected} getRowKey={(row) => row.id} />
        </section>
      ) : null}

      <section className="space-y-3 rounded-2xl border border-line bg-card p-5 shadow-sm">
        <h2 className="text-base font-semibold">Recent import runs</h2>
        {loading ? (
          <SkeletonLoader lines={4} />
        ) : history.length === 0 ? (
          <EmptyState title="No imports yet" detail="Uploaded XML, CSV, or Registrar sync runs appear here." />
        ) : (
          <DataTable columns={logColumns} rows={history} getRowKey={(row) => row.id} />
        )}
      </section>
    </div>
  );
}
