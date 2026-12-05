export type HealthResponse = {
  status: "ok" | "degraded";
  service: string;
  database: "connected" | "disconnected";
  database_name: string | null;
};
