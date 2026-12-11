import React from "react";
import { Activity, AlertTriangle, Bot, Radio, Zap } from "lucide-react";

export default function KpiBar({ wsConnected, pulse, zonesCount, predictions, emergencies }) {
  const avgCong = pulse?.avg_congestion_index ?? 0.02;
  const energyPreds = predictions.filter((p) => p.metric_name === "energy_demand_mw");
  const totalPredMw = energyPreds.reduce((acc, p) => acc + Number(p.predicted_value || 0), 0);
  const activeIncidents = emergencies.filter((e) => e.status !== "resolved").length;

  const cards = [
    {
      label: "Digital Twin Stream",
      value: wsConnected ? "LIVE (2s Pulse)" : "Reconnecting...",
      sub: `${zonesCount} Chandigarh Geo-Zones`,
      icon: Radio,
      accent: wsConnected ? "text-emerald-400" : "text-amber-400"
    },
    {
      label: "Mean Corridor Congestion",
      value: `${(avgCong * 100).toFixed(1)}%`,
      sub: "SUMO / BPR Macroscopic Twin",
      icon: Activity,
      accent: avgCong > 0.45 ? "text-rose-400" : "text-sky-400"
    },
    {
      label: "1h Forecast Grid Load",
      value: `${totalPredMw.toFixed(1)} MW`,
      sub: "HistGradientBoosting (ai_prediction)",
      icon: Zap,
      accent: "text-amber-400"
    },
    {
      label: "Active Emergencies",
      value: String(activeIncidents),
      sub: "PostGIS ST_Distance Dispatch",
      icon: AlertTriangle,
      accent: activeIncidents > 0 ? "text-rose-400" : "text-emerald-400"
    },
    {
      label: "Autonomous Agents",
      value: "5 Active",
      sub: "Traffic • Energy • Water • Env • Disaster",
      icon: Bot,
      accent: "text-indigo-400"
    }
  ];

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
      {cards.map((c) => {
        const Icon = c.icon;
        return (
          <div
            key={c.label}
            className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                {c.label}
              </span>
              <Icon className={`h-4 w-4 ${c.accent}`} />
            </div>
            <div className={`mt-2 text-2xl font-bold ${c.accent}`}>{c.value}</div>
            <div className="mt-1 text-xs text-slate-400">{c.sub}</div>
          </div>
        );
      })}
    </div>
  );
}
