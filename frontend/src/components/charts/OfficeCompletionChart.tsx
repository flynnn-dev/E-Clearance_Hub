import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { OfficeStat } from "../../types/analytics";
import { AXIS, ChartTooltip, GRID } from "./chartTheme.tsx";

export function OfficeCompletionChart({ offices }: { offices: OfficeStat[] }) {
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={offices} layout="vertical" margin={{ left: 16 }}>
          <CartesianGrid stroke={GRID} horizontal={false} />
          <XAxis type="number" domain={[0, 100]} stroke={AXIS} tick={{ fill: AXIS, fontSize: 12 }} unit="%" />
          <YAxis type="category" dataKey="office_name" stroke={AXIS} tick={{ fill: AXIS, fontSize: 12 }} width={120} />
          <Tooltip content={<ChartTooltip />} />
          <Bar dataKey="completion_rate" name="Completion %" fill="#10B981" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
