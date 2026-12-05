import type { ReactNode } from "react";
import { useAuth } from "../features/auth/AuthProvider";
import type { Role } from "../types/auth";
import { EmptyState } from "./EmptyState";

type RequireRoleProps = {
  roles: Role[];
  children: ReactNode;
};

export function RequireRole({ roles, children }: RequireRoleProps) {
  const { user } = useAuth();
  if (!user) {
    return null;
  }
  if (!roles.includes(user.role)) {
    return (
      <EmptyState
        title="This page is outside your role"
        detail="The server still enforces this rule. Use the sidebar to open a page for your account."
      />
    );
  }
  return children;
}
