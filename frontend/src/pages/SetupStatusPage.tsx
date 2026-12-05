import { AlertCircle, CheckCircle2, Database, LoaderCircle, Server } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AppHeader } from "../components/AppHeader";
import api from "../services/api";
import type { HealthResponse } from "../types/health";

type PageState =
  | { kind: "loading" }
  | { kind: "connected"; health: HealthResponse }
  | { kind: "failed"; message: string };

export function SetupStatusPage() {
  const [state, setState] = useState<PageState>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function loadHealth() {
      setState({ kind: "loading" });
      try {
        const response = await api.get<HealthResponse>("/api/health/", {
          signal: controller.signal,
        });
        if (response.data.database === "connected") {
          setState({ kind: "connected", health: response.data });
          return;
        }
        setState({
          kind: "failed",
          message: "Django answered, but it could not reach MariaDB.",
        });
      } catch (error) {
        if (controller.signal.aborted) {
          return;
        }
        const message =
          error instanceof Error ? error.message : "The health request failed.";
        setState({ kind: "failed", message });
      }
    }

    void loadHealth();
    return () => controller.abort();
  }, [attempt]);

  return (
    <main className="min-h-screen">
      <AppHeader
        label="Connection check"
        action={
          <Link className="text-sm font-semibold text-primary" to="/">
            Sign in
          </Link>
        }
      />

      <section className="mx-auto grid max-w-5xl gap-6 px-6 py-8 lg:grid-cols-[1.4fr_0.8fr]">
        <article className="rounded-2xl border border-line bg-card p-6 shadow-sm">
          <h2 className="text-lg font-semibold">API connection</h2>
          <p className="mt-2 text-sm leading-6 text-muted">
            This page asks Django whether MariaDB is reachable. The browser
            never opens a database connection.
          </p>

          <div className="mt-6 rounded-xl bg-primary-pale p-5">
            {state.kind === "loading" && (
              <p className="flex items-center gap-3 text-ink">
                <LoaderCircle className="animate-spin text-primary" aria-hidden="true" />
                Checking <code className="text-sm">GET /api/health/</code>
              </p>
            )}

            {state.kind === "connected" && (
              <div>
                <p className="flex items-center gap-3 font-semibold text-cleared">
                  <CheckCircle2 aria-hidden="true" />
                  Backend and database are connected
                </p>
                <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                  <div>
                    <dt className="text-muted">Service</dt>
                    <dd className="font-medium">{state.health.service}</dd>
                  </div>
                  <div>
                    <dt className="text-muted">Database</dt>
                    <dd className="font-medium">{state.health.database_name}</dd>
                  </div>
                </dl>
              </div>
            )}

            {state.kind === "failed" && (
              <div>
                <p className="flex items-center gap-3 font-semibold text-hold">
                  <AlertCircle aria-hidden="true" />
                  Connection check failed
                </p>
                <p className="mt-3 text-sm text-ink">{state.message}</p>
              </div>
            )}
          </div>

          <button
            type="button"
            className="mt-6 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white"
            onClick={() => setAttempt((value) => value + 1)}
          >
            Check again
          </button>
        </article>

        <aside className="rounded-2xl border border-line bg-card p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Request path</h2>
          <ol className="mt-4 space-y-4 text-sm">
            <li className="flex gap-3">
              <Server className="mt-0.5 shrink-0 text-primary" aria-hidden="true" />
              <span>React sends the request with Axios to the Hub API.</span>
            </li>
            <li className="flex gap-3">
              <Server className="mt-0.5 shrink-0 text-primary" aria-hidden="true" />
              <span>Django REST Framework receives it at <code>/api/health/</code>.</span>
            </li>
            <li className="flex gap-3">
              <Database className="mt-0.5 shrink-0 text-primary" aria-hidden="true" />
              <span>Django ORM checks MariaDB through XAMPP.</span>
            </li>
          </ol>
        </aside>
      </section>
    </main>
  );
}
