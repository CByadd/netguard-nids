export function StatCard({
  label,
  value,
  tone = "default",
}: {
  label: string;
  value: string | number;
  tone?: "default" | "critical";
}) {
  return (
    <div className="rounded border border-slate-200 bg-white p-4">
      <div className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`mt-1 text-2xl font-semibold ${tone === "critical" ? "text-red-700" : "text-slate-900"}`}>
        {value}
      </div>
    </div>
  );
}
