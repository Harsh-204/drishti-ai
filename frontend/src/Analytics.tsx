import { useQuery } from "@tanstack/react-query";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { dataOptions, Loading } from "./core";
export default function Analytics() {
  const { data: d, error } = useQuery(dataOptions("/analytics"));
  if (error) return <p>{error.message}</p>;
  if (!d) return <Loading />;
  return (
    <div className="stack">
      <h1>Inspection analytics</h1>
      <p>
        Operational data for work orders visible to you. Includes previous
        evidence versions.
      </p>
      <div className="metrics">
        {Object.entries({
          Inspections: d.total,
          "Reviews completed": d.completed,
          "Missing evidence": d.missing,
          Escalations: d.total
            ? Math.round((d.escalated / d.total) * 100) + "%"
            : "—",
          Contradictions: d.detected,
          Resolved: d.resolved,
          "Mean media latency": d.latency == null ? "—" : d.latency + " ms",
          "Estimated API cost":
            d.cost == null ? "Unavailable" : "$" + d.cost.toFixed(4),
        }).map(([k, v]) => (
          <div className="panel" key={k}>
            <p>{k}</p>
            <h2>{String(v)}</h2>
          </div>
        ))}
      </div>
      <section className="panel">
        <h2>Image quality</h2>
        {d.quality.some((x: { count: number }) => x.count) ? (
          <ResponsiveContainer height={240}>
            <BarChart data={d.quality}>
              <XAxis dataKey="name" />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="count" fill="#0f9488" maxBarSize={80} />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p>No photographs assessed yet.</p>
        )}
      </section>
    </div>
  );
}
