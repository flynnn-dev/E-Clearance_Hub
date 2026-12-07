import { StatusBadge } from "./StatusBadge";
import type { ClearanceStatus } from "./StatusBadge";

export type OfficeStatusItem = {
  id?: number;
  office_code?: string;
  office_name: string;
  status: ClearanceStatus;
  hold_reason?: string;
};

export function OfficeStatusList({
  offices,
  tone = "card",
}: {
  offices: OfficeStatusItem[];
  tone?: "card" | "panel";
}) {
  const surface = tone === "panel" ? "bg-elevated" : "bg-card";
  return (
    <ul className={`min-w-0 divide-y divide-line overflow-hidden rounded-2xl border border-line ${surface}`}>
      {offices.map((office) => (
        <li
          key={office.id ?? office.office_code ?? office.office_name}
          className="flex min-h-14 items-center justify-between gap-4 px-4 py-3"
        >
          <div className="min-w-0">
            <p className="text-sm font-medium break-words">{office.office_name}</p>
            {office.status === "HOLD" && office.hold_reason ? (
              <p className="mt-1 text-xs leading-5 text-hold">What to do: {office.hold_reason}</p>
            ) : null}
          </div>
          <StatusBadge status={office.status} />
        </li>
      ))}
    </ul>
  );
}
