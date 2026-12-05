import { useState } from "react";
import type { FormEvent } from "react";
import { fieldClass } from "./FormInput";
import { StatusBadge } from "./StatusBadge";
import api from "../services/api";
import type { SlipVerification } from "../types/clearance";
import { apiErrorMessage } from "../utils/apiError";

export function SlipCheck() {
  const [qrText, setQrText] = useState("");
  const [result, setResult] = useState<SlipVerification | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const response = await api.post<SlipVerification>("/api/clearance/slip/verify/", {
        qr_text: qrText.trim(),
      });
      setResult(response.data);
    } catch (caught) {
      setError(apiErrorMessage(caught, "This slip could not be verified."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
      <h2 className="text-base font-semibold">Check a signed slip</h2>
      <p className="mt-2 max-w-3xl text-sm leading-6 text-muted">
        Paste the verification code from a student slip. The Hub accepts it only while that student is still cleared.
      </p>
      <form className="mt-4 space-y-3" onSubmit={(event) => void onSubmit(event)}>
        <label className="block text-sm font-medium text-ink">
          Verification code
          <textarea
            className={`${fieldClass} min-h-20 font-mono`}
            value={qrText}
            onChange={(event) => setQrText(event.target.value)}
            placeholder="DNSC1|student-id|issued-time|signature"
          />
        </label>
        <button
          type="submit"
          className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
          disabled={busy || qrText.trim() === ""}
        >
          {busy ? "Checking..." : "Check slip"}
        </button>
      </form>
      {error ? <p className="mt-3 text-sm text-hold">{error}</p> : null}
      {result ? (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-primary-pale px-4 py-3 text-sm">
          <div>
            <p className="font-medium">
              {result.full_name} · {result.student_id}
            </p>
            <p className="text-muted">{result.program}</p>
          </div>
          <StatusBadge status={result.overall_status} />
        </div>
      ) : null}
    </section>
  );
}
