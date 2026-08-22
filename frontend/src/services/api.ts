import type {
  DashboardSummary,
  DetectionEvent,
  Device,
  Incident,
  IncidentDetail,
  IncidentStatus,
  ModelInfo,
  NetworkFlow,
  RuleInfo,
  Severity,
} from "../types/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${body}`);
  }
  return response.json() as Promise<T>;
}

function query(params: Record<string, string | number | undefined>): string {
  const usable = Object.entries(params).filter(([, v]) => v !== undefined && v !== "");
  if (usable.length === 0) return "";
  return "?" + new URLSearchParams(usable.map(([k, v]) => [k, String(v)])).toString();
}

export const api = {
  getDashboardSummary: () => request<DashboardSummary>("/api/dashboard/summary"),

  listTraffic: (params: { limit?: number; offset?: number; source_ip?: string } = {}) =>
    request<NetworkFlow[]>(`/api/traffic${query(params)}`),

  listDetections: (params: { limit?: number; offset?: number; severity?: Severity } = {}) =>
    request<DetectionEvent[]>(`/api/detections${query(params)}`),

  getDetection: (id: number) => request<DetectionEvent>(`/api/detections/${id}`),

  listIncidents: (params: { limit?: number; offset?: number; status?: IncidentStatus } = {}) =>
    request<Incident[]>(`/api/incidents${query(params)}`),

  getIncident: (id: number) => request<IncidentDetail>(`/api/incidents/${id}`),

  updateIncidentStatus: (id: number, status: IncidentStatus) =>
    request<Incident>(`/api/incidents/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  listDevices: (params: { limit?: number; offset?: number } = {}) =>
    request<Device[]>(`/api/devices${query(params)}`),

  listModels: () => request<ModelInfo[]>("/api/models"),

  listRules: () => request<RuleInfo[]>("/api/rules"),

  listScenarios: () => request<string[]>("/api/simulator/scenarios"),

  runScenario: (scenario: string) =>
    request<Incident | null>(`/api/simulator/run/${scenario}`, { method: "POST" }),
};
