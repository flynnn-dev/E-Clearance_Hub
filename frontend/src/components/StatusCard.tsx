import type { ReactNode } from "react";

type StatusCardProps = {
  title: string;
  children: ReactNode;
};

export function StatusCard({ title, children }: StatusCardProps) {
  return (
    <section className="rounded-xl border border-dnsc-line bg-white p-5 shadow-sm">
      <h2 className="text-sm font-medium text-dnsc-muted">{title}</h2>
      <div className="mt-3">{children}</div>
    </section>
  );
}
