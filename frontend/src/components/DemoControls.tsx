import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

const SCENARIO_LABELS: Record<string, string> = {
  normal: "Normal Traffic",
  port_scan: "Port Scan",
  connection_flood: "Connection Flood",
  repeated_failed_connections: "Repeated Failed Connections",
  traffic_anomaly: "Traffic Anomaly",
};

/** Runs a named scenario through the real detection pipeline (spec section
 * 19/26 — the demo mode is never a frontend-only animation). */
export function DemoControls({ onRun }: { onRun?: () => void }) {
  const { data: scenarios } = useApi(() => api.listScenarios());
  const [running, setRunning] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<string | null>(null);

  async function trigger(scenario: string) {
    setRunning(scenario);
    setLastResult(null);
    try {
      const incident = await api.runScenario(scenario);
      setLastResult(
        incident ? `Created/updated ${incident.incident_number}` : "No incident — traffic looked normal",
      );
      onRun?.();
    } catch (err) {
      setLastResult(`Failed: ${err}`);
    } finally {
      setRunning(null);
    }
  }

  if (!scenarios) return null;

  return (
    <div className="rounded border border-slate-200 bg-white p-4">
      <h2 className="mb-3 text-sm font-semibold text-slate-900">Demo Mode</h2>
      <p className="mb-3 text-xs text-slate-500">
        Runs generated traffic through the real detection pipeline — same code path as live traffic.
      </p>
      <div className="flex flex-wrap gap-2">
        {scenarios.map((scenario) => (
          <button
            key={scenario}
            onClick={() => trigger(scenario)}
            disabled={running !== null}
            className="rounded border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            {running === scenario ? "Running…" : SCENARIO_LABELS[scenario] ?? scenario}
          </button>
        ))}
      </div>
      {lastResult && <p className="mt-3 text-xs text-slate-600">{lastResult}</p>}
    </div>
  );
}
