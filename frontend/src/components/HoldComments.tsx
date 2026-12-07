type HoldComment = {
  office_name: string;
  status: string;
  hold_reason?: string;
};

export function HoldComments({ offices }: { offices: HoldComment[] }) {
  const holds = offices.filter((office) => office.status === "HOLD" && office.hold_reason);
  if (holds.length === 0) {
    return null;
  }

  return (
    <section className="rounded-2xl border border-hold/40 bg-card p-5 shadow-sm">
      <h2 className="text-base font-semibold">What you need to do</h2>
      <p className="mt-1 text-sm text-muted">Finish each comment below. The hold stays until that office clears it.</p>
      <ul className="mt-4 space-y-3">
        {holds.map((office) => (
          <li key={office.office_name} className="rounded-xl bg-primary-pale px-4 py-3">
            <p className="text-sm font-medium">{office.office_name}</p>
            <p className="mt-1 text-sm leading-6 text-ink">{office.hold_reason}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
