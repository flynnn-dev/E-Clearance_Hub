import { StatusBadge } from "./StatusBadge";

export function StatusLegend() {
  return (
    <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
      <h2 className="text-base font-semibold">Clearance labels</h2>
      <p className="mt-1 text-sm leading-6 text-muted">
        CLEARED requires every office. HOLD overrides PENDING. These are live office results.
      </p>
      <div className="mt-4 flex flex-wrap gap-2">
        <StatusBadge status="CLEARED" />
        <StatusBadge status="HOLD" />
        <StatusBadge status="PENDING" />
      </div>
    </section>
  );
}
