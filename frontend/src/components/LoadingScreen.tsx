import { LoaderCircle } from "lucide-react";
import { DnscLogo } from "./DnscLogo";

export function LoadingScreen({ message }: { message: string }) {
  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden bg-canvas px-6">
      <div className="pointer-events-none absolute -top-24 left-1/2 h-80 w-[36rem] -translate-x-1/2 rounded-full bg-[radial-gradient(circle,rgb(52_211_153_/_0.28),transparent_68%)]" />
      <div className="relative flex flex-col items-center text-center">
        <DnscLogo size={96} />
        <p className="mt-4 text-lg font-semibold">DNSC e-Clearance Hub</p>
        <p className="mt-1 text-sm text-muted">Preparing your clearance dashboard...</p>
        <LoaderCircle className="mt-4 animate-spin text-primary" aria-hidden="true" />
        {message ? <p className="mt-2 text-xs text-muted">{message}</p> : null}
      </div>
    </main>
  );
}
