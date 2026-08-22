import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { SeverityBadge } from "../components/SeverityBadge";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { RISK_BAND_STYLES, riskBand } from "../utils/severity";
import type { IncidentStatus } from "../types/api";

const STATUSES: IncidentStatus[] = ["new", "investigating", "confirmed", "resolved", "false_positive"];

export function IncidentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const incidentId = Number(id);
  const { data: incident, error, loading, reload } = useApi(() => api.getIncident(incidentId), [incidentId]);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [updating, setUpdating] = useState(false);

  async function handleStatusChange(newStatus: IncidentStatus) {
    setStatusError(null);
    setUpdating(true);
    try {
      await api.updateIncidentStatus(incidentId, newStatus);
      reload();
    } catch (err) {
      setStatusError(
        String(err).includes("409")
          ? "That status change isn't allowed from the current status."
          : `Failed to update status: ${err}`,
      );
    } finally {
      setUpdating(false);
    }
  }

  if (loading) return <p className="text-sm text-slate-500">Loading incident…</p>;
  if (error) return <p className="text-sm text-red-700">Failed to load incident: {error}</p>;
  if (!incident) return null;

  const band = riskBand(incident.risk_score);
  const bandStyle = RISK_BAND_STYLES[band];

  return (
    <div className="flex flex-col gap-6">
      <div>
        <Link to="/incidents" className="text-xs text-slate-500 underline-offset-2 hover:underline">
          ← Back to incidents
        </Link>
      </div>

      <div className="flex flex-col gap-3 rounded border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
              {`Incident ${incident.incident_number}`}
            </div>
            <h1 className="mt-0.5 text-xl font-semibold text-slate-900">{incident.title}</h1>
          </div>
          <SeverityBadge severity={incident.severity} />
        </div>

        <div className="grid grid-cols-2 gap-4 border-t border-slate-100 pt-4 sm:grid-cols-4">
          <div>
            <div className="text-xs text-slate-500">Risk Score</div>
            <span className={`mt-0.5 inline-block rounded px-2 py-0.5 text-sm font-semibold ${bandStyle.bg} ${bandStyle.text}`}>
              {incident.risk_score.toFixed(0)}
            </span>
          </div>
          <div>
            <div className="text-xs text-slate-500">Confidence</div>
            <div className="mt-0.5 text-sm font-semibold">{Math.round(incident.confidence * 100)}%</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">Source</div>
            <div className="mt-0.5 font-mono text-sm">{incident.source}</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">Target</div>
            <div className="mt-0.5 font-mono text-sm">{incident.target}</div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
          <span>First seen: {new Date(incident.first_seen).toLocaleString()}</span>
          <span>Last seen: {new Date(incident.last_seen).toLocaleString()}</span>
          {incident.detection_methods.length > 0 && (
            <span>Detection method(s): {incident.detection_methods.join(", ")}</span>
          )}
        </div>

        <div className="flex items-center gap-2 border-t border-slate-100 pt-4">
          <label className="text-xs font-medium text-slate-500">Status</label>
          <select
            value={incident.status}
            disabled={updating}
            onChange={(e) => handleStatusChange(e.target.value as IncidentStatus)}
            className="rounded border border-slate-300 px-2 py-1 text-sm disabled:opacity-50"
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s.replace("_", " ")}
              </option>
            ))}
          </select>
          {statusError && <span className="text-xs text-red-700">{statusError}</span>}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="rounded border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Evidence</h2>
          {incident.evidence.length === 0 ? (
            <p className="text-sm text-slate-500">No evidence linked yet.</p>
          ) : (
            <ul className="flex flex-col gap-2 text-sm">
              {incident.evidence.map((e) => (
                <li key={e.id} className="rounded bg-slate-50 px-3 py-2">
                  <div className="text-xs uppercase tracking-wide text-slate-400">{e.evidence_type}</div>
                  <div>{e.description}</div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Timeline</h2>
          {incident.timeline.length === 0 ? (
            <p className="text-sm text-slate-500">No timeline entries yet.</p>
          ) : (
            <ol className="flex flex-col gap-2 text-sm">
              {incident.timeline.map((entry, i) => (
                <li key={i} className="flex gap-3">
                  <span className="w-20 shrink-0 whitespace-nowrap font-mono text-xs text-slate-400">
                    {new Date(entry.timestamp).toLocaleTimeString()}
                  </span>
                  <span>{entry.description}</span>
                </li>
              ))}
            </ol>
          )}
        </section>
      </div>
    </div>
  );
}
