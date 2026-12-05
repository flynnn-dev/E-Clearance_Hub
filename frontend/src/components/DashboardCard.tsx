import type { ReactNode } from "react";
import { Link } from "react-router-dom";

type DashboardCardProps = {
  label: string;
  value: string;
  hint: string;
  icon?: ReactNode;
  to?: string;
};

export function DashboardCard({ label, value, hint, icon, to }: DashboardCardProps) {
  const article = (
    <article className="h-full rounded-2xl border border-line bg-card p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-medium text-muted">{label}</p>
        {icon ? <span className="text-primary">{icon}</span> : null}
      </div>
      <p className="mt-3 text-2xl font-semibold text-ink">{value}</p>
      <p className="mt-2 text-sm leading-6 text-muted">{hint}</p>
    </article>
  );
  if (!to) {
    return article;
  }
  return (
    <Link to={to} className="block h-full rounded-2xl focus:outline-none focus-visible:ring-2 focus-visible:ring-primary">
      {article}
    </Link>
  );
}
