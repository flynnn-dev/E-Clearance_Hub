import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { ChartTooltip } from "./chartTheme.tsx";

export function ClearanceProgressChart({ completed, total }: { completed: number; total: number }) {
  const remaining = Math.max(total - completed, 0);
  const percent = total === 0 ? 0 : Math.round((completed / total) * 100);
  const slices = [
    { name: "Completed offices", value: completed, fill: "#34D399" },
    { name: "Incomplete offices", value: remaining, fill: "#25443A" },
  ];
  return (
    <div className="relative h-72">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={slices} dataKey="value" nameKey="name" innerRadius={68} outerRadius={96}>
            {slices.map((slice) => (
              <Cell key={slice.name} fill={slice.fill} />
            ))}
          </Pie>
          <Tooltip content={<ChartTooltip />} />
        </PieChart>
      </ResponsiveContainer>
      <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
        <div className="text-center">
          <p className="text-2xl font-semibold">{percent}%</p>
          <p className="text-xs text-muted">Complete</p>
        </div>
      </div>
    </div>
  );
}
