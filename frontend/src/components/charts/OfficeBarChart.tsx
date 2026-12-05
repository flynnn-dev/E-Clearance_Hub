import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { OfficeStat } from "../../types/analytics";
import { AXIS, ChartTooltip, GRID, STATUS_COLORS } from "./chartTheme.tsx";

export function OfficeBarChart({ offices }: { offices: OfficeStat[] }) {
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={offices}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="office_name" stroke={AXIS} tick={{ fill: AXIS, fontSize: 12 }} />
          <YAxis stroke={AXIS} tick={{ fill: AXIS, fontSize: 12 }} allowDecimals={false} />
          <Tooltip content={<ChartTooltip />} />
          <Legend />
          <Bar dataKey="cleared" name="CLEARED" fill={STATUS_COLORS.CLEARED} radius={[4, 4, 0, 0]} />
          <Bar dataKey="pending" name="PENDING" fill={STATUS_COLORS.PENDING} radius={[4, 4, 0, 0]} />
          <Bar dataKey="hold" name="HOLD" fill={STATUS_COLORS.HOLD} radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
