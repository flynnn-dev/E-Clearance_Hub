import { AlertCircle, CheckCircle2, Clock } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export type ClearanceStatus = "CLEARED" | "HOLD" | "PENDING";

const styles: Record<ClearanceStatus, string> = {
  CLEARED: "bg-[#064e3b] text-cleared",
  HOLD: "bg-[#3a1c22] text-hold",
  PENDING: "bg-[#3a3018] text-pending",
};

const icons: Record<ClearanceStatus, LucideIcon> = {
  CLEARED: CheckCircle2,
  HOLD: AlertCircle,
  PENDING: Clock,
};

export function StatusBadge({ status }: { status: ClearanceStatus }) {
  const Icon = icons[status];
  return (
    <span className={`inline-flex h-7 shrink-0 items-center justify-center gap-1.5 whitespace-nowrap rounded-full px-2.5 text-xs font-semibold leading-none ${styles[status]}`}>
      <Icon size={12} aria-hidden="true" />
      {status}
    </span>
  );
}
