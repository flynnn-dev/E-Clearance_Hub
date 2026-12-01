export type HealthStatus = {
  status: "ok" | "unavailable";
  service?: string;
  authentication: "session";
  database?: string;
};
