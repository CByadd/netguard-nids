import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";

export function TrafficPage() {
  const [sourceIp, setSourceIp] = useState("");
  const { data, error, loading } = useApi(() => api.listTraffic({ source_ip: sourceIp || undefined, limit: 200 }), [sourceIp]);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">Network Activity</h1>
        <input
          type="text"
          placeholder="Filter by source IP…"
          value={sourceIp}
          onChange={(e) => setSourceIp(e.target.value)}
          className="w-56 rounded border border-slate-300 px-2 py-1 text-sm"
        />
      </div>

      {loading && <p className="text-sm text-slate-500">Loading…</p>}
      {error && <p className="text-sm text-red-700">Failed to load traffic: {error}</p>}

      {data && (
        <div className="overflow-x-auto rounded border border-slate-200 bg-white">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Timestamp</th>
                <th className="px-3 py-2">Source</th>
                <th className="px-3 py-2">Destination</th>
                <th className="px-3 py-2">Protocol</th>
                <th className="px-3 py-2">Port</th>
                <th className="px-3 py-2">Bytes</th>
                <th className="px-3 py-2">Origin</th>
              </tr>
            </thead>
            <tbody>
              {data.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-3 py-6 text-center text-slate-400">
                    No flows recorded yet.
                  </td>
                </tr>
              )}
              {data.map((flow) => (
                <tr key={flow.id} className="border-b border-slate-100 last:border-0 hover:bg-slate-50">
                  <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                    {new Date(flow.timestamp).toLocaleString()}
                  </td>
                  <td className="px-3 py-2 font-mono text-xs">
                    {flow.source_ip}:{flow.source_port}
                  </td>
                  <td className="px-3 py-2 font-mono text-xs">
                    {flow.destination_ip}:{flow.destination_port}
                  </td>
                  <td className="px-3 py-2">{flow.protocol}</td>
                  <td className="px-3 py-2">{flow.destination_port}</td>
                  <td className="px-3 py-2">{flow.byte_count.toLocaleString()}</td>
                  <td className="px-3 py-2 text-xs uppercase text-slate-500">{flow.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
