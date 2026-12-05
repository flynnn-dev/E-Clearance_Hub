import { Link } from "react-router-dom";
import { AppHeader } from "../components/AppHeader";

export function UnauthorizedPage() {
  return (
    <main className="min-h-screen">
      <AppHeader label="Access limited" />
      <section className="mx-auto max-w-xl px-6 py-10">
        <article className="rounded-2xl border border-line bg-card p-6 shadow-sm">
          <h2 className="text-lg font-semibold">This page is outside your role</h2>
          <p className="mt-2 text-sm leading-6 text-muted">
            The server decides what each account can open. Hiding a button in
            the browser is not enough, so this page appears when a route does
            not match the signed-in role.
          </p>
          <Link
            className="mt-6 inline-block rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white"
            to="/account"
          >
            Back to your account
          </Link>
        </article>
      </section>
    </main>
  );
}
