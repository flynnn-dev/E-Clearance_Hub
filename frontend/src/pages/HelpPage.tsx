import { StatusBadge } from "../components/StatusBadge";

export function HelpPage() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold">Help</h1>
        <p className="mt-1 text-sm text-muted">How clearance status works in this Hub.</p>
      </header>
      <section className="rounded-2xl border border-line bg-card p-5">
        <ul className="space-y-4 text-sm">
          <li className="flex items-start gap-3">
            <StatusBadge status="CLEARED" />
            <p className="text-muted">Every required office has signed off. The signed slip is available.</p>
          </li>
          <li className="flex items-start gap-3">
            <StatusBadge status="HOLD" />
            <p className="text-muted">An office recorded a reason. Overall clearance stays on hold until that office changes it.</p>
          </li>
          <li className="flex items-start gap-3">
            <StatusBadge status="PENDING" />
            <p className="text-muted">At least one office has not signed off, and no office has placed a hold.</p>
          </li>
        </ul>
      </section>
      <section className="rounded-2xl border border-line bg-card p-5 text-sm text-muted">
        <p>Staff can sign off only for the office assigned to their account. Students see only their own record.</p>
      </section>
    </div>
  );
}
