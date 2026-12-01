import { Loader2, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusCard } from "../components/StatusCard";
import { api } from "../services/api";
import type { HealthStatus } from "../types/health";

const OFFICES = [
  "Registrar",
  "Library",
  "Accounting/Cashier",
  "Student Affairs",
] as const;

type ConnectionState =
  | { kind: "loading" }
  | { kind: "ready"; health: HealthStatus; csrfReady: boolean }
  | { kind: "error"; message: string };

export function SetupPage() {
  const [connection, setConnection] = useState<ConnectionState>({ kind: "loading" });

  const load = useCallback(async () => {
    setConnection({ kind: "loading" });
    try {
      const healthResponse = await api.get<HealthStatus>("/api/v1/health/");
      const csrfResponse = await api.get<{ csrfToken: string }>("/api/v1/auth/csrf/");
      setConnection({
        kind: "ready",
        health: healthResponse.data,
        csrfReady: Boolean(csrfResponse.data.csrfToken),
      });
    } catch {
      setConnection({
        kind: "error",
        message: "The Hub API did not respond. Start the Django server, then try again.",
      });
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="min-h-screen">
      <header className="bg-dnsc-green text-white">
        <div className="mx-auto flex max-w-5xl items-center gap-4 px-5 py-5">
          <div>
            <p className="text-xs font-medium tracking-wide text-dnsc-yellow">
              Davao del Norte State College
            </p>
            <h1 className="text-2xl font-semibold">DNSC e-Clearance Hub</h1>
          </div>
        </div>
        <div className="h-1 bg-dnsc-yellow" />
      </header>

      <main className="mx-auto grid max-w-5xl gap-4 px-5 py-8 md:grid-cols-2">
        <StatusCard title="API connection">
          {connection.kind === "loading" && (
            <p className="flex items-center gap-2 text-dnsc-ink">
              <Loader2 className="animate-spin text-dnsc-green" aria-hidden="true" size={18} />
              Checking the Hub API
            </p>
          )}
          {connection.kind === "error" && (
            <div className="space-y-3">
              <p className="text-dnsc-ink">{connection.message}</p>
              <button
                type="button"
                onClick={() => void load()}
                className="inline-flex items-center gap-2 rounded-lg bg-dnsc-green px-4 py-2 text-sm font-medium text-white hover:bg-dnsc-green-dark"
              >
                <RefreshCw aria-hidden="true" size={16} />
                Try again
              </button>
            </div>
          )}
          {connection.kind === "ready" && (
            <div className="space-y-2 text-dnsc-ink">
              <p className="font-medium text-dnsc-green">Connected</p>
              <p>Database: PostgreSQL</p>
              <p>Authentication: Django session cookies</p>
              <p>{connection.csrfReady ? "CSRF cookie is ready for login." : "CSRF cookie was not set."}</p>
            </div>
          )}
        </StatusCard>

        <StatusCard title="Participating offices">
          <ol className="space-y-2">
            {OFFICES.map((office, index) => (
              <li key={office} className="flex items-center gap-3">
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-dnsc-yellow text-sm font-medium text-dnsc-ink">
                  {index + 1}
                </span>
                {office}
              </li>
            ))}
          </ol>
        </StatusCard>

        <section className="rounded-xl border border-dnsc-line bg-white p-5 shadow-sm md:col-span-2">
          <h2 className="text-sm font-medium text-dnsc-muted">Project setup</h2>
          <p className="mt-3 max-w-3xl text-dnsc-ink">
            This screen confirms that the React app can reach the Django API.
            Student, staff, and administrator dashboards, login, and the startup
            splash screen are built in later phases. Place the official DNSC logo
            at frontend/public/dnsc-logo.png before those screens are designed.
          </p>
        </section>
      </main>
    </div>
  );
}
