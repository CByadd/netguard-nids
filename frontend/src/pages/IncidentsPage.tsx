import { useState } from "react";
import { Link } from "react-router-dom";
import { SeverityBadge } from "../components/SeverityBadge";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { riskBand, RISK_BAND_STYLES } from "../utils/severity";
import type { IncidentStatus } from "../types/api";

const STATUSES: IncidentStatus[] = ["new", "investigating", "confirmed", "resolved", "false_positive"];

export function IncidentsPage() {
  const [status, setStatus] = useState<IncidentStatus | "">("");
  const { data, error, loading } = useApi(
    () => api.listIncidents({ status: status || undefined, limit: 200 }),
    [status],
  );

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">Incidents</h1>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value as IncidentStatus | "")}
          className="rounded border border-slate-300 px-2 py-1 text-sm"
        >
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s.replace("_", " ")}
            </option>
          ))}
        </select>
      </div>

      {loading && <p className="text-sm text-slate-500">Loading…</p>}
      {error && <p className="text-sm text-red-700">Failed to load incidents: {error}</p>}

      {data && (
        <div className="overflow-x-auto rounded border border-slate-200 bg-white">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Incident</th>
                <th className="px-3 py-2">Threat</th>
                <th className="px-3 py-2">Severity</th>
                <th className="px-3 py-2">Risk</th>
                <th className="px-3 py-2">Source</th>
                <th className="px-3 py-2">Target</th>
                <th className="px-3 py-2">First Seen</th>
                <th className="px-3 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-3 py-6 text-center text-slate-400">
                    No incidents recorded yet.
                  </td>
                </tr>
              )}
              {data.map((incident) => {
                const band = riskBand(incident.risk_score);
                const bandStyle = RISK_BAND_STYLES[band];
                return (
                  <tr key={incident.id} className="border-b border-slate-100 last:border-0 hover:bg-slate-50">
                    <td className="px-3 py-2">
                      <Link to={`/incidents/${incident.id}`} className="font-medium text-slate-900 underline-offset-2 hover:underline">
                        {incident.incident_number}
                      </Link>
                    </td>
                    <td className="px-3 py-2">{incident.title}</td>
                    <td className="px-3 py-2">
                      <SeverityBadge severity={incident.severity} />
                    </td>
                    <td className="px-3 py-2">
                      <span className={`rounded px-2 py-0.5 text-xs font-medium ${bandStyle.bg} ${bandStyle.text}`}>
                        {incident.risk_score.toFixed(0)}
                      </span>
                    </td>
                    <td className="px-3 py-2 font-mono text-xs">{incident.source}</td>
                    <td className="px-3 py-2 font-mono text-xs">{incident.target}</td>
                    <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                      {new Date(incident.first_seen).toLocaleString()}
                    </td>
                    <td className="px-3 py-2 text-xs uppercase text-slate-500">{incident.status.replace("_", " ")}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
