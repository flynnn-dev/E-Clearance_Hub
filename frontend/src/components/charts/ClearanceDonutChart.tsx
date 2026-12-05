import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

import { ChartTooltip, STATUS_COLORS } from "./chartTheme.tsx";
import type { ClearanceStatus } from "../StatusBadge";

type Slice = { status: ClearanceStatus; count: number };

export function ClearanceDonutChart({ slices, centerLabel }: { slices: Slice[]; centerLabel: string }) {
  const total = slices.reduce((sum, slice) => sum + slice.count, 0);
  return (
    <div className="relative h-72">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={slices} dataKey="count" nameKey="status" innerRadius={68} outerRadius={96} paddingAngle={2}>
            {slices.map((slice) => (
              <Cell key={slice.status} fill={STATUS_COLORS[slice.status]} />
            ))}
          </Pie>
          <Tooltip content={<ChartTooltip />} />
        </PieChart>
      </ResponsiveContainer>
      <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
        <div className="text-center">
          <p className="text-2xl font-semibold">{total}</p>
          <p className="text-xs text-muted">{centerLabel}</p>
        </div>
      </div>
    </div>
  );
}
