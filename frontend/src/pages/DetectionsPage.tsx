import { useState } from "react";
import { SeverityBadge } from "../components/SeverityBadge";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { Severity } from "../types/api";

const SEVERITIES: Severity[] = ["critical", "high", "medium", "low"];

export function DetectionsPage() {
  const [severity, setSeverity] = useState<Severity | "">("");
  const { data, error, loading } = useApi(
    () => api.listDetections({ severity: severity || undefined, limit: 200 }),
    [severity],
  );

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">Detections</h1>
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value as Severity | "")}
          className="rounded border border-slate-300 px-2 py-1 text-sm"
        >
          <option value="">All severities</option>
          {SEVERITIES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      {loading && <p className="text-sm text-slate-500">Loading…</p>}
      {error && <p className="text-sm text-red-700">Failed to load detections: {error}</p>}

      {data && (
        <div className="overflow-x-auto rounded border border-slate-200 bg-white">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Time</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Severity</th>
                <th className="px-3 py-2">Confidence</th>
                <th className="px-3 py-2">Source</th>
                <th className="px-3 py-2">Target</th>
                <th className="px-3 py-2">Method</th>
                <th className="px-3 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-3 py-6 text-center text-slate-400">
                    No detections recorded yet.
                  </td>
                </tr>
              )}
              {data.map((d) => (
                <tr key={d.id} className="border-b border-slate-100 last:border-0 hover:bg-slate-50">
                  <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                    {new Date(d.timestamp).toLocaleString()}
                  </td>
                  <td className="px-3 py-2">{d.detection_type}</td>
                  <td className="px-3 py-2">
                    <SeverityBadge severity={d.severity} />
                  </td>
                  <td className="px-3 py-2">{Math.round(d.confidence * 100)}%</td>
                  <td className="px-3 py-2 font-mono text-xs">{d.source_ip}</td>
                  <td className="px-3 py-2 font-mono text-xs">{d.destination_ip}</td>
                  <td className="px-3 py-2 text-xs uppercase text-slate-500">{d.detection_method}</td>
                  <td className="px-3 py-2 text-xs uppercase text-slate-500">{d.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
