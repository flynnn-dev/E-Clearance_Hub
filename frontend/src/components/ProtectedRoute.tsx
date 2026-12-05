import { Navigate } from "react-router-dom";
import type { ReactNode } from "react";
import { useAuth } from "../features/auth/AuthProvider";
import type { Role } from "../types/auth";
import { LoadingScreen } from "./LoadingScreen";

type ProtectedRouteProps = {
  children: ReactNode;
  roles?: Role[];
};

export function ProtectedRoute({ children, roles }: ProtectedRouteProps) {
  const { user, ready } = useAuth();

  if (!ready) {
    return <LoadingScreen message="Checking your session" />;
  }

  if (!user) {
    return <Navigate to="/" replace />;
  }

  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return children;
}
