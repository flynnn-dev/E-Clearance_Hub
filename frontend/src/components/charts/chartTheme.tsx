import type { ClearanceStatus } from "../StatusBadge";

export const STATUS_COLORS: Record<ClearanceStatus, string> = {
  CLEARED: "#34D399",
  PENDING: "#FBBF24",
  HOLD: "#F15B65",
};

export const AXIS = "#A7BDB3";
export const GRID = "#25443A";

type TipItem = { name?: string; value?: number | string; color?: string };

export function ChartTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: readonly TipItem[];
  label?: string | number;
}) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }
  return (
    <div className="rounded-xl border border-line bg-elevated px-3 py-2 text-xs text-ink shadow-lg">
      {label ? <p className="mb-1 font-semibold">{label}</p> : null}
      {payload.map((item) => (
        <p key={`${item.name}-${item.value}`}>
          <span style={{ color: item.color }}>{item.name}</span>: {item.value}
        </p>
      ))}
    </div>
  );
}
