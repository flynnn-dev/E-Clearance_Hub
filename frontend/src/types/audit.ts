export type AuditEvent = {
  id: number;
  action: string;
  actor_username: string;
  actor_role: string;
  target: string;
  detail: string;
  created_at: string;
};

export type AuditList = {
  count: number;
  page: number;
  page_size: number;
  results: AuditEvent[];
};

export const AUDIT_ACTION_LABELS: Record<string, string> = {
  LOGIN: "Sign in",
  LOGIN_FAILED: "Sign-in rejected",
  LOGOUT: "Sign out",
  CLEARANCE: "Clearance",
  IMPORT: "Import",
  REPORT: "Report",
  SLIP: "Clearance slip",
};
