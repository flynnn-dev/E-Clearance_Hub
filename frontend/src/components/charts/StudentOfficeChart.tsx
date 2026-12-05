import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ClearanceStatus } from "../StatusBadge";
import { AXIS, ChartTooltip, GRID, STATUS_COLORS } from "./chartTheme.tsx";

export function StudentOfficeChart({
  offices,
}: {
  offices: { office_name: string; status: ClearanceStatus }[];
}) {
  const data = offices.map((office) => ({
    label: `${office.office_name} · ${office.status}`,
    signed_off: office.status === "CLEARED" ? 100 : office.status === "PENDING" ? 40 : 15,
    status: office.status,
  }));
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 24 }}>
          <CartesianGrid stroke={GRID} horizontal={false} />
          <XAxis type="number" domain={[0, 100]} stroke={AXIS} tick={{ fill: AXIS, fontSize: 12 }} />
          <YAxis type="category" dataKey="label" stroke={AXIS} tick={{ fill: AXIS, fontSize: 12 }} width={180} />
          <Tooltip content={<ChartTooltip />} />
          <Bar dataKey="signed_off" name="Progress">
            {data.map((row) => (
              <Cell key={row.label} fill={STATUS_COLORS[row.status]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
