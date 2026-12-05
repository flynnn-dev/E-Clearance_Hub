import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";
import { DnscLogo } from "../components/DnscLogo";
import { FormInput } from "../components/FormInput";
import { useAuth } from "../features/auth/AuthProvider";
import { apiErrorMessage } from "../utils/apiError";

export function LoginPage() {
  const { user, ready, login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (ready && user) {
    return <Navigate to="/dashboard" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(username.trim(), password);
    } catch (caught) {
      setError(apiErrorMessage(caught, "Login failed. Check the username and password."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden bg-canvas px-6 py-10">
      <div className="pointer-events-none absolute -top-28 left-1/2 h-80 w-[40rem] -translate-x-1/2 rounded-full bg-[radial-gradient(circle,rgb(52_211_153_/_0.28),transparent_68%)]" />
      <section className="relative w-full max-w-md rounded-3xl border border-line bg-panel p-8 shadow-lg">
        <div className="flex flex-col items-center text-center">
          <DnscLogo size={96} />
          <p className="mt-4 text-xs font-semibold tracking-wide text-primary-soft">Davao del Norte State College</p>
          <h1 className="mt-2 text-3xl font-semibold">DNSC e-Clearance Hub</h1>
          <p className="mt-2 text-sm leading-6 text-muted">Student Clearance Management System</p>
        </div>
        <form className="mt-6" onSubmit={handleSubmit}>
          <div className="mt-6 space-y-4">
            <FormInput
              label="Username"
              name="username"
              value={username}
              autoComplete="username"
              onChange={setUsername}
            />
            <FormInput
              label="Password"
              name="password"
              type="password"
              value={password}
              autoComplete="current-password"
              onChange={setPassword}
            />
          </div>
          {error ? (
            <p className="mt-4 text-sm font-medium text-hold" role="alert">
              {error}
            </p>
          ) : null}
          <button
            type="submit"
            disabled={submitting || !ready}
            className="mt-6 w-full rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
          >
            {submitting ? "Signing in" : "Sign in"}
          </button>
          <p className="mt-4 text-sm text-muted">
            <Link className="font-medium text-primary" to="/setup">
              Check the API connection
            </Link>
          </p>
        </form>
      </section>
    </main>
  );
}
