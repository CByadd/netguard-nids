import type { Severity } from "../types/api";
import { severityStyle } from "../utils/severity";

export function SeverityBadge({ severity }: { severity: Severity }) {
  const style = severityStyle(severity);
  return (
    <span className={`inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-xs font-medium ${style.bg} ${style.text}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} aria-hidden="true" />
      {style.label}
    </span>
  );
}
