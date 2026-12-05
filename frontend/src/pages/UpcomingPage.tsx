import { useLocation } from "react-router-dom";
import { EmptyState } from "../components/EmptyState";
import { useAuth } from "../features/auth/AuthProvider";
import { navigationFor } from "../features/navigation/nav";

export function UpcomingPage() {
  const { user } = useAuth();
  const location = useLocation();
  const item = user ? navigationFor(user).find((entry) => entry.to === location.pathname) : undefined;

  return (
    <EmptyState
      title={item?.label ?? "This section"}
      detail={item?.detail ?? "This part of the Hub is built in a later phase."}
    />
  );
}
