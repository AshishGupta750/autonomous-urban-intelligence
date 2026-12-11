import React from "react";
import { CheckCircle2, ShieldAlert, Siren } from "lucide-react";

export default function AgentFeed({ decisions, emergencies, onApproveDecision, onResolveEmergency }) {
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <ShieldAlert className="h-4 w-4 text-indigo-400" />
            Multi-Agent Decisions & Safety Guardrails
          </h3>
          <span className="text-xs text-slate-400">{decisions.length} logged</span>
        </div>

        <div className="max-h-[340px] space-y-2.5 overflow-y-auto pr-1">
          {decisions.map((d) => (
            <div
              key={d.id}
              className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-indigo-300">
                  {d.agent_name} • {d.zone_code}
                </span>
                <span
                  className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                    d.is_advisory_only
                      ? "bg-amber-500/20 text-amber-300"
                      : "bg-emerald-500/20 text-emerald-300"
                  }`}
                >
                  {d.is_advisory_only ? "Awaiting Operator" : "Executed"}
                </span>
              </div>
              <div className="mt-1 font-mono text-[11px] text-slate-300">
                {d.action_type} → {d.target_entity} ({d.parameter_value} {d.unit})
              </div>
              <p className="mt-1 text-slate-400">{d.rationale}</p>
              {d.is_advisory_only && (
                <button
                  onClick={() => onApproveDecision(d.id)}
                  className="mt-2 inline-flex items-center gap-1 rounded bg-amber-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-amber-400"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Approve Override
                </button>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Siren className="h-4 w-4 text-rose-400" />
            Emergency Dispatch & Green-Wave Preemption
          </h3>
          <span className="text-xs text-slate-400">{emergencies.length} events</span>
        </div>

        <div className="max-h-[340px] space-y-2.5 overflow-y-auto pr-1">
          {emergencies.map((ev) => (
            <div
              key={ev.id}
              className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold uppercase text-rose-300">
                  #{ev.id} {ev.incident_type} (Severity {ev.severity}/5)
                </span>
                <span
                  className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                    ev.status === "resolved"
                      ? "bg-slate-800 text-slate-400"
                      : "bg-rose-500/20 text-rose-300"
                  }`}
                >
                  {ev.status}
                </span>
              </div>
              <div className="mt-1 text-slate-300">
                Responder: <span className="font-medium">{ev.assigned_facility_name}</span> • ETA:{" "}
                <span className="font-mono text-emerald-300">{ev.estimated_eta_s}s</span>
              </div>
              <div className="mt-0.5 text-[11px] text-slate-400">
                Coords: ({ev.latitude}, {ev.longitude}) • Origin: {ev.data_origin}
              </div>
              {ev.status !== "resolved" && (
                <button
                  onClick={() => onResolveEmergency(ev.id)}
                  className="mt-2 rounded bg-slate-800 px-2.5 py-1 text-[11px] font-medium text-slate-200 hover:bg-slate-700"
                >
                  Mark Resolved
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
