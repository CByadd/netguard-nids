import { useEffect } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DemoControls } from "../components/DemoControls";
import { SeverityBadge } from "../components/SeverityBadge";
import { StatCard } from "../components/StatCard";
import { useApi } from "../hooks/useApi";
import { useWebSocket } from "../hooks/useWebSocket";
import { api } from "../services/api";

export function DashboardPage() {
  const { data, error, loading, reload } = useApi(() => api.getDashboardSummary());
  const { lastEvent, connected } = useWebSocket("/api/ws/events");

  useEffect(() => {
    if (lastEvent) reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastEvent]);

  if (loading) return <p className="text-sm text-slate-500">Loading dashboard…</p>;
  if (error) return <p className="text-sm text-red-700">Failed to load dashboard: {error}</p>;
  if (!data) return null;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 text-xs text-slate-500">
          <span className={`h-1.5 w-1.5 rounded-full ${connected ? "bg-green-500" : "bg-slate-300"}`} aria-hidden="true" />
          {connected ? "Live" : "Disconnected"}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard label="Active Devices" value={data.active_devices} />
        <StatCard label="Open Incidents" value={data.open_incidents} />
        <StatCard label="Critical Incidents" value={data.critical_incidents} tone={data.critical_incidents > 0 ? "critical" : "default"} />
        <StatCard label="Total Flows" value={data.total_flows} />
      </div>

      <DemoControls onRun={reload} />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="rounded border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Threat Distribution</h2>
          {data.threat_distribution.length === 0 ? (
            <p className="text-sm text-slate-500">No incidents recorded yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={data.threat_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="attack_type" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#334155" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </section>

        <section className="rounded border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Recent Detections</h2>
          {data.recent_detections.length === 0 ? (
            <p className="text-sm text-slate-500">No detections recorded yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-left text-xs uppercase tracking-wide text-slate-500">
                    <th className="py-2 pr-2">Time</th>
                    <th className="py-2 pr-2">Type</th>
                    <th className="py-2 pr-2">Source</th>
                    <th className="py-2 pr-2">Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_detections.map((d) => (
                    <tr key={d.id} className="border-b border-slate-100 last:border-0">
                      <td className="py-2 pr-2 text-slate-500">{new Date(d.timestamp).toLocaleTimeString()}</td>
                      <td className="py-2 pr-2">{d.detection_type}</td>
                      <td className="py-2 pr-2 font-mono text-xs">{d.source_ip}</td>
                      <td className="py-2 pr-2">
                        <SeverityBadge severity={d.severity} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <p className="text-xs text-slate-400">
        <Link to="/incidents" className="underline hover:text-slate-600">
          View all incidents
        </Link>
      </p>
    </div>
  );
}
