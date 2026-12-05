import type { ReactNode } from "react";
import { DnscLogo } from "./DnscLogo";

type AppHeaderProps = {
  label: string;
  action?: ReactNode;
};

export function AppHeader({ label, action }: AppHeaderProps) {
  return (
    <header className="border-b border-line bg-card">
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-6 py-4">
        <div className="flex min-w-0 items-center gap-3">
          <DnscLogo size={44} />
          <div className="min-w-0">
            <p className="text-sm font-semibold tracking-wide text-primary">
              Davao del Norte State College
            </p>
            <h1 className="text-xl font-semibold text-ink">DNSC e-Clearance Hub</h1>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <p className="text-sm text-muted">{label}</p>
          {action}
        </div>
      </div>
    </header>
  );
}
