import React from "react";

export default function DynamicRightIntelligencePanel({
  activeLayer = "all",
  nationalData = null,
  selectionAnalysis = null
}) {
  const scopeData =
    selectionAnalysis && selectionAnalysis.selection_type !== "none"
      ? selectionAnalysis
      : nationalData || {};

  const scopeBadge =
    selectionAnalysis?.selection_type === "polygon"
      ? `Custom Polygon (${selectionAnalysis.area_km2} km²)`
      : selectionAnalysis?.selection_type === "point"
      ? `Point (${selectionAnalysis.coordinates.lat.toFixed(3)}, ${selectionAnalysis.coordinates.lon.toFixed(3)})`
      : "All India Overview";

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-[#0d1633] px-3.5 py-2 text-xs">
        <span className="font-bold uppercase tracking-wider text-sky-400">
          {activeLayer === "all" ? "Multi-Sector Feed" : `${activeLayer} Intelligence`}
        </span>
        <span className="rounded-md bg-slate-800 px-2 py-0.5 text-[11px] font-semibold text-slate-200">
          {scopeBadge}
        </span>
      </div>

      {/* ROAD LAYER PANEL */}
      {(activeLayer === "road" || activeLayer === "all") && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1633] p-4 space-y-2.5">
          <div className="text-xs font-bold text-amber-300">🛣 Corridor Congestion & Route Alerts</div>
          {(scopeData.roads || scopeData.national_roads || []).slice(0, 4).map((r) => (
            <div key={r.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-xs">
              <div className="flex items-center justify-between font-semibold text-white">
                <span>{r.name}</span>
                <span style={{ color: r.color }}>{r.condition}</span>
              </div>
              <div className="mt-1 text-[11px] text-slate-400">
                {r.speed_kph ? `${r.speed_kph} km/h • Est. ${r.est_travel_min} min` : "Traffic telemetry unavailable"} • {r.length_km} km
              </div>
            </div>
          ))}
        </div>
      )}

      {/* POWER LAYER PANEL */}
      {(activeLayer === "power" || activeLayer === "all") && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1633] p-4 space-y-2.5">
          <div className="text-xs font-bold text-amber-400">⚡ Grid Infrastructure & Demand Status</div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-xs">
            <div className="font-semibold text-white">
              Transmission Corridors Loaded: {(scopeData.transmission_lines || []).length}
            </div>
            <div className="mt-1 text-[11px] text-slate-400">
              Substations & Plants: {(scopeData.power_assets || []).length} • Operational circuit MW telemetry marked grey where public SCADA feed is unavailable.
            </div>
          </div>
          {(scopeData.power_assets || []).slice(0, 3).map((pa) => (
            <div key={pa.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-xs">
              <div className="font-semibold text-white">{pa.name}</div>
              <div className="text-[11px] text-slate-400">{pa.asset_type} • {pa.status}</div>
            </div>
          ))}
        </div>
      )}

      {/* RIVER & FLOOD PANEL */}
      {(activeLayer === "river" || activeLayer === "all") && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1633] p-4 space-y-2.5">
          <div className="text-xs font-bold text-cyan-300">🌊 River Discharge, Rainfall & Flood Polygons</div>
          {(scopeData.flood_zones || []).slice(0, 3).map((fz) => (
            <div key={fz.id} className="rounded-xl border border-rose-500/40 bg-rose-950/20 p-2.5 text-xs">
              <div className="flex justify-between font-semibold text-white">
                <span>{fz.name}</span>
                <span className="text-rose-400">{fz.risk_pct}% Risk</span>
              </div>
              <div className="mt-1 text-[11px] text-slate-300">
                24h Forecast Rain: {fz.expected_rainfall_mm} mm • Discharge: {fz.discharge_m3s ?? "N/A"} m³/s
              </div>
            </div>
          ))}
          {(scopeData.river_basins || []).slice(0, 3).map((b, i) => (
            <div key={i} className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-xs">
              <div className="flex justify-between font-semibold text-white">
                <span>{b.station} ({b.river})</span>
                <span style={{ color: b.color }}>{b.status}</span>
              </div>
              <div className="text-[11px] text-slate-400">
                Discharge: {b.current_discharge_m3s != null ? `${b.current_discharge_m3s} m³/s` : "Unavailable"} (Warn: {b.warning_m3s} m³/s)
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ENVIRONMENT & AQI PANEL */}
      {(activeLayer === "environment" || activeLayer === "all") && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1633] p-4 space-y-2.5">
          <div className="text-xs font-bold text-emerald-300">🌿 CPCB Air Quality & Pollutant Telemetry</div>
          {(scopeData.aqi_stations || [])
            .slice()
            .sort((a, b) => (b.aqi || 0) - (a.aqi || 0))
            .slice(0, 4)
            .map((st, idx) => (
              <div key={idx} className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-xs">
                <div className="flex items-center justify-between font-semibold text-white">
                  <span>{st.station}, {st.state}</span>
                  <span style={{ color: st.color }}>AQI {st.aqi ?? "N/A"} ({st.category})</span>
                </div>
                <div className="mt-1 text-[11px] text-slate-400">
                  PM2.5: {st.pm25 ?? "N/A"} • PM10: {st.pm10 ?? "N/A"} • NO₂: {st.no2 ?? "N/A"} µg/m³
                </div>
              </div>
            ))}
        </div>
      )}

      {/* EMERGENCY LAYER PANEL (India Domestic vs Cross-Border Separated) */}
      {(activeLayer === "emergency" || activeLayer === "all") && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1633] p-4 space-y-2.5">
          <div className="text-xs font-bold text-rose-400">🚨 Confirmed Indian Emergency Incidents</div>
          {(scopeData.incidents || []).length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-[11px] text-slate-400">
              No active confirmed domestic incidents in the selected boundary.
            </div>
          ) : (
            (scopeData.incidents || []).slice(0, 4).map((inc, idx) => (
              <div key={idx} className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5 text-xs">
                <div className="font-semibold text-white">{inc.title}</div>
                <div className="mt-1 text-[11px] text-slate-400">{inc.verification} • {inc.source}</div>
              </div>
            ))
          )}

          {(nationalData?.regional_cross_border || []).length > 0 && (
            <div className="pt-2 border-t border-slate-800">
              <div className="mb-1.5 text-[11px] font-bold text-slate-400">
                Cross-Border / Subcontinent Seismic Monitor
              </div>
              {nationalData.regional_cross_border.slice(0, 2).map((rb, idx) => (
                <div key={idx} className="rounded-xl border border-slate-800/80 bg-slate-950/40 p-2 text-[11px] text-slate-300 mb-1.5">
                  <div className="font-semibold">{rb.title}</div>
                  <div className="text-slate-400">{rb.relevance_note}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
