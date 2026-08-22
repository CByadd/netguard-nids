import type { Severity } from "../types/api";

// Restrained, not neon — color communicates severity, but the app stays
// legible without it (label text is always present alongside the dot).
export const SEVERITY_STYLES: Record<Severity, { dot: string; text: string; bg: string; label: string }> = {
  critical: { dot: "bg-red-600", text: "text-red-800", bg: "bg-red-50", label: "Critical" },
  high: { dot: "bg-orange-500", text: "text-orange-800", bg: "bg-orange-50", label: "High" },
  medium: { dot: "bg-yellow-500", text: "text-yellow-800", bg: "bg-yellow-50", label: "Medium" },
  low: { dot: "bg-blue-500", text: "text-blue-800", bg: "bg-blue-50", label: "Low" },
};

export function severityStyle(severity: Severity) {
  return SEVERITY_STYLES[severity] ?? {
    dot: "bg-slate-400",
    text: "text-slate-700",
    bg: "bg-slate-50",
    label: "Unknown",
  };
}

export const RISK_BAND_STYLES: Record<string, { text: string; bg: string }> = {
  low: { text: "text-blue-800", bg: "bg-blue-50" },
  medium: { text: "text-yellow-800", bg: "bg-yellow-50" },
  high: { text: "text-orange-800", bg: "bg-orange-50" },
  critical: { text: "text-red-800", bg: "bg-red-50" },
};

export function riskBand(score: number): string {
  if (score <= 25) return "low";
  if (score <= 50) return "medium";
  if (score <= 75) return "high";
  return "critical";
}
