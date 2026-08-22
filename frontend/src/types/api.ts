export type Severity = "low" | "medium" | "high" | "critical";
export type DetectionMethod = "rule" | "ml";
export type DetectionStatus = "new" | "correlated" | "dismissed";
export type IncidentStatus = "new" | "investigating" | "confirmed" | "resolved" | "false_positive";
export type TrafficSource = "dataset" | "simulated" | "live";
export type DeviceStatus = "online" | "offline" | "unknown";

export interface NetworkFlow {
  id: number;
  timestamp: string;
  source_ip: string;
  destination_ip: string;
  source_port: number;
  destination_port: number;
  protocol: string;
  packet_count: number;
  byte_count: number;
  duration: number;
  connection_state: string | null;
  source: TrafficSource;
}

export interface DetectionEvent {
  id: number;
  timestamp: string;
  source_ip: string;
  destination_ip: string;
  detection_type: string;
  detection_method: DetectionMethod;
  confidence: number;
  severity: Severity;
  anomaly_score: number | null;
  status: DetectionStatus;
  evidence: string[] | null;
}

export interface Incident {
  id: number;
  incident_number: string;
  title: string;
  attack_type: string;
  source: string;
  target: string;
  severity: Severity;
  confidence: number;
  risk_score: number;
  status: IncidentStatus;
  first_seen: string;
  last_seen: string;
}

export interface Evidence {
  id: number;
  evidence_type: string;
  description: string;
  weight: number;
  created_at: string;
}

export interface TimelineEntry {
  timestamp: string;
  description: string;
}

export interface IncidentDetail extends Incident {
  created_at: string;
  updated_at: string;
  evidence: Evidence[];
  timeline: TimelineEntry[];
  detection_methods: string[];
}

export interface Device {
  id: number;
  ip_address: string;
  hostname: string | null;
  mac_address: string | null;
  device_type: string | null;
  first_seen: string;
  last_seen: string;
  status: DeviceStatus;
}

export interface ModelInfo {
  model_name: string;
  version: string;
  training_dataset: string;
  training_date: string;
  feature_list: string[];
  evaluation_metrics: Record<string, unknown>;
  is_active: boolean;
}

export interface RuleInfo {
  rule_id: string;
  name: string;
  description: string;
  category: string;
  severity: Severity;
  parameters: Record<string, unknown>;
}

export interface ThreatDistributionEntry {
  attack_type: string;
  count: number;
}

export interface DashboardSummary {
  active_devices: number;
  open_incidents: number;
  critical_incidents: number;
  total_flows: number;
  recent_detections: DetectionEvent[];
  threat_distribution: ThreatDistributionEntry[];
}
