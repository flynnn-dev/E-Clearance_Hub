import axios from "axios";
import { useEffect, useState } from "react";
import { DnscLogo } from "../components/DnscLogo";
import { EmptyState } from "../components/EmptyState";
import { FilterDropdown } from "../components/FilterDropdown";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { useAuth } from "../features/auth/AuthProvider";
import api from "../services/api";
import type { ClearanceList } from "../types/clearance";
import { apiErrorMessage } from "../utils/apiError";

type ReportFormat = "csv" | "json" | "xml";

const FORMAT_LABELS: Record<ReportFormat, string> = {
  csv: "Download CSV",
  json: "Download JSON",
  xml: "Download XML",
};

function filenameFrom(header: string | undefined, format: ReportFormat) {
  const match = /filename="([^"]+)"/.exec(header ?? "");
  return match?.[1] || `clearance-report.${format}`;
}

async function errorFromDownload(caught: unknown) {
  if (axios.isAxiosError(caught) && caught.response?.data instanceof Blob) {
    const text = await caught.response.data.text();
    try {
      const parsed = JSON.parse(text) as { detail?: unknown };
      if (typeof parsed.detail === "string") {
        return parsed.detail;
      }
    } catch {
      return "The report could not be downloaded.";
    }
  }
  return apiErrorMessage(caught, "The report could not be downloaded.");
}

export function ReportsPage() {
  const { user } = useAuth();
  const [status, setStatus] = useState("");
  const [summary, setSummary] = useState<ClearanceList["summary"] | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [busy, setBusy] = useState<ReportFormat | "">("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    api
      .get<ClearanceList>("/api/clearance/", {
        signal: controller.signal,
        params: { page: 1, page_size: 1 },
      })
      .then((response) => {
        setSummary(response.data.summary);
        setLoadError("");
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setLoadError(apiErrorMessage(caught, "The report summary could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  async function download(format: ReportFormat) {
    setBusy(format);
    setNotice("");
    setError("");
    try {
      const response = await api.get<Blob>("/api/reports/clearance/", {
        params: { export: format, status },
        responseType: "blob",
      });
      const filename = filenameFrom(response.headers["content-disposition"] as string | undefined, format);
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      URL.revokeObjectURL(url);
      setNotice(`Downloaded ${filename}. This download was added to the audit log.`);
    } catch (caught) {
      setError(await errorFromDownload(caught));
    } finally {
      setBusy("");
    }
  }

  if (!user) {
    return null;
  }
  if (loading) {
    return <SkeletonLoader lines={4} />;
  }
  if (loadError) {
    return <EmptyState title="Reports unavailable" detail={loadError} />;
  }

  const scope = user.role === "ADMIN" ? "all four offices" : (user.office?.office_name ?? "your office");

  return (
    <div className="space-y-4">
      <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
        <div className="flex items-center gap-3">
          <DnscLogo size={44} />
          <div>
            <p className="text-xs font-semibold tracking-wide text-primary">Davao del Norte State College</p>
            <h2 className="text-base font-semibold">DNSC e-Clearance Hub report</h2>
          </div>
        </div>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-muted">
          This file covers {scope}. Email addresses are not included. A hold filter keeps only students on hold.
          An empty status includes cleared, hold, and pending records.
        </p>
        {summary ? (
          <p className="mt-3 text-sm">
            {summary.cleared} cleared, {summary.hold} on hold, {summary.pending} pending.
          </p>
        ) : null}
        <div className="mt-4 max-w-sm">
          <FilterDropdown
            label="Status"
            value={status}
            options={[
              { value: "", label: "All statuses" },
              { value: "CLEARED", label: "Cleared" },
              { value: "HOLD", label: "Hold" },
              { value: "PENDING", label: "Pending" },
            ]}
            onChange={setStatus}
          />
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          {(Object.keys(FORMAT_LABELS) as ReportFormat[]).map((format) => (
            <button
              key={format}
              type="button"
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
              disabled={busy !== ""}
              onClick={() => void download(format)}
            >
              {busy === format ? "Preparing..." : FORMAT_LABELS[format]}
            </button>
          ))}
        </div>
        {notice ? <p className="mt-4 text-sm text-ink">{notice}</p> : null}
        {error ? <p className="mt-4 text-sm text-hold">{error}</p> : null}
      </section>
    </div>
  );
}
