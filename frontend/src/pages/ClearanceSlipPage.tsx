import axios from "axios";
import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { DnscLogo } from "../components/DnscLogo";
import { EmptyState } from "../components/EmptyState";
import { OfficeStatusList } from "../components/OfficeStatusList";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { StatusBadge } from "../components/StatusBadge";
import api from "../services/api";
import type { ClearanceSlip } from "../types/clearance";
import { apiErrorMessage } from "../utils/apiError";

function formatWhen(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export function ClearanceSlipPage() {
  const [slip, setSlip] = useState<ClearanceSlip | null>(null);
  const [image, setImage] = useState("");
  const [blocked, setBlocked] = useState("");
  const [missing, setMissing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    api
      .get<ClearanceSlip>("/api/clearance/slip/", { signal: controller.signal })
      .then((response) => {
        setSlip(response.data);
        setBlocked("");
      })
      .catch((caught) => {
        if (controller.signal.aborted) {
          return;
        }
        if (axios.isAxiosError(caught) && caught.response?.status === 404) {
          setMissing(true);
          return;
        }
        if (axios.isAxiosError(caught) && caught.response?.status === 403) {
          setBlocked(apiErrorMessage(caught, "A clearance slip is available only when every office has approved."));
          return;
        }
        setError(apiErrorMessage(caught, "The clearance slip could not be loaded."));
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!slip) {
      return;
    }
    let cancelled = false;
    QRCode.toDataURL(slip.qr_text, { margin: 1, width: 220, errorCorrectionLevel: "M" })
      .then((url) => {
        if (!cancelled) {
          setImage(url);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError("The QR code could not be drawn.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [slip]);

  if (loading) {
    return <SkeletonLoader lines={5} />;
  }
  if (error) {
    return <EmptyState title="Clearance slip unavailable" detail={error} />;
  }
  if (missing) {
    return (
      <EmptyState
        title="No linked student record"
        detail="An administrator can link this account to a student ID. The slip appears after every office has approved."
      />
    );
  }
  if (blocked || !slip) {
    return (
      <EmptyState
        title="No clearance slip yet"
        detail={blocked || "A clearance slip is available only when every office has approved."}
      />
    );
  }

  return (
    <div className="mx-auto max-w-xl">
      <article className="rounded-2xl border border-line bg-card p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <DnscLogo size={56} />
          <div>
            <p className="text-xs font-semibold tracking-wide text-primary">Davao del Norte State College</p>
            <h2 className="mt-1 text-lg font-semibold">e-Clearance slip</h2>
          </div>
        </div>
        <p className="mt-1 text-sm text-muted">Signed by the Hub. A later hold makes this code fail a check.</p>
        <div className="mt-5 flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-base font-semibold">{slip.full_name}</p>
            <p className="text-sm text-muted">{slip.student_id}</p>
            <p className="mt-1 text-sm">{slip.program}</p>
            <p className="text-sm text-muted">Year {slip.year_level}</p>
          </div>
          <StatusBadge status={slip.overall_status} />
        </div>
        <div className="mt-4">
          <OfficeStatusList offices={slip.offices} />
        </div>
        <div className="mt-5 flex flex-col items-center gap-3">
          {image ? <img src={image} alt="Signed clearance QR code" width={220} height={220} /> : <SkeletonLoader lines={3} />}
          <p className="text-center text-xs text-muted">Issued {formatWhen(slip.issued_at)}</p>
        </div>
        <p className="mt-4 break-all rounded-xl bg-canvas px-3 py-2 font-mono text-xs text-muted">{slip.qr_text}</p>
        <p className="mt-3 text-sm text-muted">
          Staff can paste that code on Clearance Management. Your office results stay on{" "}
          <Link className="font-semibold text-primary" to="/my-clearance">
            My Clearance
          </Link>
          .
        </p>
      </article>
    </div>
  );
}
