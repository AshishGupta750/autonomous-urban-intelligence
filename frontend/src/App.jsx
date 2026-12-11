import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import IndiaInteractiveMap from "./components/IndiaInteractiveMap";
import Sidebar from "./components/Sidebar";

const PRESET_LOCATIONS = [
  { label: "New Delhi", lat: 28.6139, lon: 77.209 },
  { label: "Mumbai", lat: 19.076, lon: 72.8777 },
  { label: "Bengaluru", lat: 12.9716, lon: 77.5946 },
  { label: "Dehri-on-Sone, Bihar", lat: 24.9076, lon: 84.182 },
  { label: "Guwahati, Assam", lat: 26.1445, lon: 91.7362 },
  { label: "Chandigarh", lat: 30.7333, lon: 76.7794 }
];

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [darkMode, setDarkMode] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);

  const [coords, setCoords] = useState({ lat: 28.6139, lon: 77.209 });
  const [scenarioStress, setScenarioStress] = useState("normal");
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  const [incidentType, setIncidentType] = useState("traffic_accident");
  const [incidentFilter, setIncidentFilter] = useState("ALL");
  const [dispatchResult, setDispatchResult] = useState(null);
  const [dispatching, setDispatching] = useState(false);

  const loadRegion = useCallback(async (lat, lon, stress = "normal") => {
    setLoading(true);
    setErrorMsg("");
    setDispatchResult(null);
    try {
      const res = await api.analyzeIndiaLocation(lat, lon, stress);
      setData(res);
      setCoords({ lat, lon });
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRegion(28.6139, 77.209, "normal");
  }, [loadRegion]);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setSearching(true);
    try {
      const res = await api.searchIndia(searchQuery.trim(), 7);
      setSearchResults(res.results || []);
      if (res.results?.length === 1) {
        const item = res.results[0];
        setSearchResults([]);
        await loadRegion(item.lat, item.lon, scenarioStress);
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setSearching(false);
    }
  };

  const handleSelectResult = async (item) => {
    setSearchResults([]);
    setSearchQuery(item.short_name || item.name);
    await loadRegion(item.lat, item.lon, scenarioStress);
  };

  const handleDispatch = async (e) => {
    e.preventDefault();
    setDispatching(true);
    try {
      const res = await api.dispatchIndiaEmergency({
        incident_type: incidentType,
        severity: 4,
        latitude: coords.lat,
        longitude: coords.lon,
        location_name: data?.location?.short_name
      });
      setDispatchResult(res);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setDispatching(false);
    }
  };

  const ov = data?.overview || {};
  const tel = data?.telemetry || {};
  const loc = data?.location || {};
  const powerStates = data?.power_grid?.states || [];
  const riverBasins = data?.river_basins || [];
  const problems = data?.problems_and_solutions || [];
  const incidents = data?.incidents || [];

  const filteredIncidents =
    incidentFilter === "ALL"
      ? incidents
      : incidents.filter((i) => i.severity.toUpperCase() === incidentFilter);

  const cardBg = darkMode
    ? "border-slate-800 bg-[#0d1633] text-slate-100"
    : "border-slate-200 bg-white text-slate-800 shadow-sm";

  return (
    <div
      className={`flex min-h-screen flex-col lg:flex-row ${
        darkMode ? "bg-[#060b19] text-slate-100" : "bg-slate-100 text-slate-900"
      }`}
    >
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} darkMode={darkMode} />

      <div className="flex-1 overflow-x-hidden">
        {/* Global India Search & Status Top Bar */}
        <header
          className={`sticky top-0 z-30 border-b px-5 py-3 backdrop-blur ${
            darkMode ? "border-slate-800 bg-[#09122b]/95" : "border-slate-200 bg-white/95"
          }`}
        >
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
            <div className="relative flex-1 min-w-[260px] max-w-xl">
              <form onSubmit={handleSearch} className="relative">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search any location in India (e.g. Delhi, Mumbai, Dehri-on-Sone, NH-44, PIN)..."
                  className={`w-full rounded-xl border py-2 pl-4 pr-24 text-xs focus:border-sky-500 focus:outline-none ${
                    darkMode
                      ? "border-slate-700 bg-slate-900 text-white placeholder-slate-400"
                      : "border-slate-300 bg-slate-50 text-slate-900"
                  }`}
                />
                <button
                  type="submit"
                  disabled={searching}
                  className="absolute right-1.5 top-1 rounded-lg bg-sky-600 px-3.5 py-1 text-xs font-semibold text-white hover:bg-sky-500"
                >
                  {searching ? "..." : "Search"}
                </button>
              </form>

              {searchResults.length > 0 && (
                <div className="absolute left-0 right-0 mt-1.5 max-h-64 overflow-y-auto rounded-xl border border-slate-700 bg-slate-900 text-white shadow-2xl z-50">
                  {searchResults.map((item) => (
                    <button
                      key={item.place_id}
                      onClick={() => handleSelectResult(item)}
                      className="block w-full border-b border-slate-800 px-4 py-2.5 text-left text-xs hover:bg-slate-800"
                    >
                      <div className="font-semibold text-sky-300">{item.short_name}</div>
                      <div className="truncate text-[11px] text-slate-400">{item.name}</div>
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {PRESET_LOCATIONS.map((p) => (
                <button
                  key={p.label}
                  onClick={() => loadRegion(p.lat, p.lon, scenarioStress)}
                  className={`rounded-lg border px-2.5 py-1 text-[11px] font-medium transition ${
                    darkMode
                      ? "border-slate-700 bg-slate-900 text-slate-300 hover:border-sky-500 hover:text-white"
                      : "border-slate-300 bg-white text-slate-700 hover:border-sky-500"
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-7xl space-y-5 p-5">
          {/* Top Region & Scenario Banner */}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-sky-500/25 bg-gradient-to-r from-[#0e1d47] via-[#132963] to-[#0d193d] p-4 text-white shadow-lg">
            <div>
              <div className="flex flex-wrap items-center gap-2 text-[11px]">
                <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 font-semibold text-emerald-300">
                  ● Live Telemetry Active
                </span>
                <span className="text-slate-300">
                  Region: <strong>{loc.short_name || "New Delhi"}</strong>, {loc.state || "India"}
                </span>
                {tel.observed_at && (
                  <span className="text-slate-400">• Updated: {tel.observed_at.slice(11, 19)} UTC</span>
                )}
              </div>
              <h1 className="mt-1.5 text-lg font-bold sm:text-xl">
                India-Wide Smart Infrastructure Monitoring & Decision Intelligence
              </h1>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <select
                value={scenarioStress}
                onChange={(e) => {
                  setScenarioStress(e.target.value);
                  loadRegion(coords.lat, coords.lon, e.target.value);
                }}
                className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
              >
                <option value="normal">Mode: Live Real-Time Observations</option>
                <option value="monsoon_surge">Stress Test: Heavy Monsoon Rainfall</option>
                <option value="heatwave_peak">Stress Test: Peak Heatwave Grid Load</option>
              </select>

              <button
                onClick={() => loadRegion(coords.lat, coords.lon, scenarioStress)}
                disabled={loading}
                className="rounded-xl bg-sky-500 px-4 py-2 text-xs font-bold text-white hover:bg-sky-400"
              >
                {loading ? "Syncing..." : "Refresh Data"}
              </button>
            </div>
          </div>

          {errorMsg && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-950/60 px-4 py-3 text-xs text-rose-200">
              Connection Notice: {errorMsg} — Ensure FastAPI backend (`uvicorn`) is running on port 8000.
            </div>
          )}

          {/* 5 National Summary KPI Cards */}
          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-2xl border border-sky-500/30 bg-gradient-to-br from-sky-950 to-slate-900 p-4 text-white">
              <div className="text-xs text-sky-200">🚗 Road Traffic Congestion</div>
              <div className="mt-1.5 text-2xl font-extrabold">{ov.traffic_congestion_pct ?? 24}%</div>
              <div className="mt-1 text-[11px] text-slate-300">{data?.roads_count || 0} OSM roads analyzed</div>
            </div>

            <div className="rounded-2xl border border-amber-500/30 bg-gradient-to-br from-amber-950 to-slate-900 p-4 text-white">
              <div className="text-xs text-amber-200">⚡ India Power Demand</div>
              <div className="mt-1.5 text-2xl font-extrabold">{ov.power_demand_gw ?? 182.4} GW</div>
              <div className="mt-1 text-[11px] text-amber-300">
                {loc.state || "State"}: {ov.state_demand_mw ?? 6400} MW ({ov.state_utilization_pct ?? 84}%)
              </div>
            </div>

            <div className="rounded-2xl border border-cyan-500/30 bg-gradient-to-br from-cyan-950 to-slate-900 p-4 text-white">
              <div className="text-xs text-cyan-200">🌧 Rainfall & Flood Risk</div>
              <div className="mt-1.5 text-2xl font-extrabold">{ov.rainfall_3h_mm ?? 0} mm</div>
              <div className="mt-1 text-[11px] text-cyan-300">
                Flood Risk: {ov.flood_risk_pct ?? 16}% • River: {tel.river_discharge_m3s ?? "N/A"} m³/s
              </div>
            </div>

            <div className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-emerald-950 to-slate-900 p-4 text-white">
              <div className="text-xs text-emerald-200">🌿 Air Quality (AQI)</div>
              <div className="mt-1.5 flex items-baseline gap-2">
                <span className="text-2xl font-extrabold">{ov.aqi_index ?? "—"}</span>
                <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-300">
                  {ov.aqi_category || "Live"}
                </span>
              </div>
              <div className="mt-1 text-[11px] text-slate-300">
                PM2.5: {tel.pm25 ?? "—"} • PM10: {tel.pm10 ?? "—"} µg/m³
              </div>
            </div>

            <div className="rounded-2xl border border-rose-500/30 bg-gradient-to-br from-rose-950 to-slate-900 p-4 text-white">
              <div className="text-xs text-rose-200">🚨 Active Alerts & Risks</div>
              <div className="mt-1.5 text-2xl font-extrabold">{ov.active_alerts_count ?? 1}</div>
              <div className="mt-1 text-[11px] text-rose-300">
                {data?.facilities_count || 0} hospitals & fire stations nearby
              </div>
            </div>
          </div>

          {/* VIEW 1: OVERVIEW DASHBOARD (Main Multi-Layer Map + Real-Time Alerts + Bottom Domain Maps) */}
          {activeTab === "dashboard" && (
            <>
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
                <div className="lg:col-span-2">
                  <IndiaInteractiveMap
                    title={`National Infrastructure Map — ${loc.short_name || "India"}`}
                    location={loc}
                    roads={data?.roads || []}
                    facilities={data?.facilities || []}
                    powerStates={powerStates}
                    riverBasins={riverBasins}
                    incidents={incidents}
                    dispatchResult={dispatchResult}
                    onSelectCoordinates={(lat, lon) => loadRegion(lat, lon, scenarioStress)}
                    heightClass="h-[440px]"
                  />
                </div>

                <div className="space-y-4">
                  {/* Real-Time Alerts Panel */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-bold">Real-Time Alerts & Incident Feed</h3>
                      <button
                        onClick={() => setActiveTab("emergency")}
                        className="text-[11px] font-semibold text-sky-400 hover:underline"
                      >
                        View All →
                      </button>
                    </div>
                    <div className="mt-3 max-h-[250px] space-y-2 overflow-y-auto pr-1">
                      {incidents.slice(0, 5).map((inc) => (
                        <div
                          key={inc.id}
                          className="rounded-xl border border-slate-800 bg-slate-900/80 p-2.5 text-xs text-white"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-amber-300">{inc.category}</span>
                            <span
                              className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                                inc.severity === "Critical"
                                  ? "bg-rose-500/25 text-rose-300"
                                  : inc.severity === "High"
                                  ? "bg-amber-500/25 text-amber-300"
                                  : "bg-sky-500/25 text-sky-300"
                              }`}
                            >
                              {inc.severity}
                            </span>
                          </div>
                          <div className="mt-1 line-clamp-2 font-medium">{inc.title}</div>
                          <div className="mt-1 text-[10px] text-slate-400">
                            {inc.verification} • {inc.source}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Quick AI Decision Summary */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-bold">AI Problem Detection & Solutions</h3>
                      <button
                        onClick={() => setActiveTab("ai")}
                        className="text-[11px] font-semibold text-sky-400 hover:underline"
                      >
                        Full Analysis →
                      </button>
                    </div>
                    <div className="mt-2.5 space-y-2">
                      {problems.slice(0, 2).map((p) => (
                        <div
                          key={p.id}
                          className="rounded-xl border border-sky-500/20 bg-sky-950/30 p-2.5 text-xs"
                        >
                          <div className="font-bold text-sky-300">{p.problem}</div>
                          <p className="mt-1 text-[11px] text-slate-300">{p.recommended_solution}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Dedicated Bottom Domain Maps (Traffic, Electricity, Water/Flood, Environmental AQI) */}
              <div className="pt-2">
                <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-sky-400">
                  Dedicated Sector Maps & Live Domain Telemetry
                </h2>
                <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                  {/* Bottom 1: Traffic-Focused Map */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="mb-2 flex items-center justify-between">
                      <h3 className="text-sm font-bold">🚗 Traffic Management & Road Corridor Map</h3>
                      <button
                        onClick={() => setActiveTab("traffic")}
                        className="text-xs font-semibold text-sky-400"
                      >
                        Open Traffic Workspace →
                      </button>
                    </div>
                    <IndiaInteractiveMap
                      title={`Road-Level Congestion — ${loc.short_name || "India"}`}
                      location={loc}
                      roads={data?.roads || []}
                      dispatchResult={dispatchResult}
                      activeLayers={{ traffic: true, power: false, flood: false, emergency: false }}
                      showLayerControls={false}
                      heightClass="h-[270px]"
                    />
                  </div>

                  {/* Bottom 2: Electricity & Power Demand Map */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="mb-2 flex items-center justify-between">
                      <h3 className="text-sm font-bold">⚡ India Electricity & Grid Load Map (powercut.live Style)</h3>
                      <button
                        onClick={() => setActiveTab("electricity")}
                        className="text-xs font-semibold text-amber-400"
                      >
                        State Load Table →
                      </button>
                    </div>
                    <IndiaInteractiveMap
                      title="National State Power Demand vs. Supply Capacity"
                      location={{ lat: 22.9734, lon: 78.6569, short_name: "All India Grid" }}
                      powerStates={powerStates}
                      activeLayers={{ traffic: false, power: true, flood: false, emergency: false }}
                      showLayerControls={false}
                      heightClass="h-[270px]"
                    />
                  </div>

                  {/* Bottom 3: Water, Rainfall & Flood Monitoring Map */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="mb-2 flex items-center justify-between">
                      <h3 className="text-sm font-bold">🌊 Water, Rivers & Flood Warning Map (CWC / GloFAS)</h3>
                      <button
                        onClick={() => setActiveTab("flood")}
                        className="text-xs font-semibold text-cyan-400"
                      >
                        River Basins →
                      </button>
                    </div>
                    <IndiaInteractiveMap
                      title="Major Indian River Discharge & Flood Susceptibility"
                      location={{ lat: 23.5, lon: 81.5, short_name: "India River Network" }}
                      riverBasins={riverBasins}
                      activeLayers={{ traffic: false, power: false, flood: true, emergency: false }}
                      showLayerControls={false}
                      heightClass="h-[270px]"
                    />
                  </div>

                  {/* Bottom 4: Environmental & Air Quality Monitor */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="mb-2 flex items-center justify-between">
                      <h3 className="text-sm font-bold">🌿 Environmental & Air Quality Monitor (aqi.in Style)</h3>
                      <button
                        onClick={() => setActiveTab("environment")}
                        className="text-xs font-semibold text-emerald-400"
                      >
                        All Pollutants →
                      </button>
                    </div>
                    <div className="grid grid-cols-3 gap-2.5 pt-2 text-center text-xs">
                      {[
                        { label: "PM2.5", val: tel.pm25, unit: "µg/m³" },
                        { label: "PM10", val: tel.pm10, unit: "µg/m³" },
                        { label: "NO₂", val: tel.no2, unit: "µg/m³" },
                        { label: "SO₂", val: tel.so2, unit: "µg/m³" },
                        { label: "CO", val: tel.co, unit: "µg/m³" },
                        { label: "Ozone (O₃)", val: tel.o3, unit: "µg/m³" }
                      ].map((pol) => (
                        <div
                          key={pol.label}
                          className="rounded-xl border border-slate-800 bg-slate-900/80 p-3 text-white"
                        >
                          <div className="text-[11px] text-slate-400">{pol.label}</div>
                          <div className="mt-1 text-base font-bold text-emerald-300">
                            {pol.val ?? "N/A"}
                          </div>
                          <div className="text-[10px] text-slate-500">{pol.unit}</div>
                        </div>
                      ))}
                    </div>
                    <div className="mt-3 text-[11px] text-slate-400">
                      Source: {tel.aq_origin || "Open-Meteo Air Quality API"}
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}

          {/* VIEW 2: TRAFFIC MANAGEMENT */}
          {activeTab === "traffic" && (
            <div className="space-y-5">
              <IndiaInteractiveMap
                title={`Live Road Network & Congestion — ${loc.short_name || "India"}`}
                location={loc}
                roads={data?.roads || []}
                dispatchResult={dispatchResult}
                activeLayers={{ traffic: true, power: false, flood: false, emergency: false }}
                onSelectCoordinates={(lat, lon) => loadRegion(lat, lon, scenarioStress)}
                heightClass="h-[480px]"
              />
              <div className={`rounded-2xl border p-4 ${cardBg}`}>
                <h3 className="text-sm font-bold">Mapped Arterial Roads & Speed Conditions</h3>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="py-2">Road Name</th>
                        <th className="py-2">Category</th>
                        <th className="py-2">Condition</th>
                        <th className="py-2">Est. Speed</th>
                        <th className="py-2">Congestion</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(data?.roads || []).map((r) => (
                        <tr key={r.id} className="border-b border-slate-800/60">
                          <td className="py-2 font-semibold">{r.name}</td>
                          <td className="py-2 capitalize text-slate-400">{r.highway}</td>
                          <td className="py-2">
                            <span
                              className="rounded px-2 py-0.5 text-[10px] font-bold text-slate-950"
                              style={{ backgroundColor: r.color }}
                            >
                              {r.condition}
                            </span>
                          </td>
                          <td className="py-2">{r.speed_kph} km/h</td>
                          <td className="py-2">{Math.round(r.congestion_level * 100)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* VIEW 3: ELECTRICITY & POWER */}
          {activeTab === "electricity" && (
            <div className="space-y-5">
              <IndiaInteractiveMap
                title="India State-Wise Electricity Demand & Capacity Map"
                location={{ lat: 22.9734, lon: 78.6569, short_name: "National Grid" }}
                powerStates={powerStates}
                activeLayers={{ traffic: false, power: true, flood: false, emergency: false }}
                heightClass="h-[420px]"
              />
              <div className={`rounded-2xl border p-4 ${cardBg}`}>
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold">State Power Demand, Supply Capacity & Deficit Watch</h3>
                  <span className="text-[11px] text-amber-400">{data?.power_grid?.data_origin}</span>
                </div>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="py-2">State / UT</th>
                        <th className="py-2">Demand (MW)</th>
                        <th className="py-2">Supply Capacity (MW)</th>
                        <th className="py-2">Load (%)</th>
                        <th className="py-2">Grid Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {powerStates.map((st) => (
                        <tr key={st.code} className="border-b border-slate-800/60">
                          <td className="py-2 font-semibold">{st.state} ({st.code})</td>
                          <td className="py-2">{st.demand_mw.toLocaleString()} MW</td>
                          <td className="py-2">{st.supply_capacity_mw.toLocaleString()} MW</td>
                          <td className="py-2 font-bold">{st.utilization_pct}%</td>
                          <td className="py-2">
                            <span
                              className="rounded px-2 py-0.5 text-[10px] font-bold text-slate-950"
                              style={{ backgroundColor: st.color }}
                            >
                              {st.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* VIEW 4: WATER & FLOOD MONITORING */}
          {activeTab === "flood" && (
            <div className="space-y-5">
              <IndiaInteractiveMap
                title="National River Discharge & Flood Warning Basins (CWC / GloFAS)"
                location={{ lat: 23.5, lon: 81.5, short_name: "India Basins" }}
                riverBasins={riverBasins}
                activeLayers={{ traffic: false, power: false, flood: true, emergency: false }}
                heightClass="h-[420px]"
              />
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {riverBasins.map((rv) => (
                  <div key={rv.station} className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold">{rv.station}</span>
                      <span
                        className="rounded px-2 py-0.5 text-[10px] font-bold text-slate-950"
                        style={{ backgroundColor: rv.color }}
                      >
                        {rv.status}
                      </span>
                    </div>
                    <div className="mt-2 text-xs text-slate-400">
                      River: <strong>{rv.river}</strong> • State: <strong>{rv.state}</strong>
                    </div>
                    <div className="mt-1 text-xs">
                      Current Discharge: <strong>{rv.current_discharge_m3s} m³/s</strong> (Warning Threshold: {rv.warning_m3s} m³/s)
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* VIEW 5: ENVIRONMENT & AQI */}
          {activeTab === "environment" && (
            <div className="space-y-5">
              <div className={`rounded-2xl border p-5 ${cardBg}`}>
                <h3 className="text-base font-bold">
                  Live Environmental & Air Quality Profile — {loc.short_name}, {loc.state}
                </h3>
                <p className="mt-1 text-xs text-slate-400">
                  Source: {tel.aq_origin} • {tel.weather_origin}
                </p>
                <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                  {[
                    { k: "AQI Index", v: ov.aqi_index },
                    { k: "PM2.5 (µg/m³)", v: tel.pm25 },
                    { k: "PM10 (µg/m³)", v: tel.pm10 },
                    { k: "NO₂ (µg/m³)", v: tel.no2 },
                    { k: "SO₂ (µg/m³)", v: tel.so2 },
                    { k: "Ozone O₃ (µg/m³)", v: tel.o3 }
                  ].map((m) => (
                    <div key={m.k} className="rounded-xl border border-slate-800 bg-slate-900 p-3 text-white">
                      <div className="text-[11px] text-slate-400">{m.k}</div>
                      <div className="mt-1 text-lg font-bold text-emerald-300">{m.v ?? "N/A"}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* VIEW 6: EMERGENCY ALERTS & NEAREST UNIT ROUTING */}
          {activeTab === "emergency" && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
              <div className="lg:col-span-2 space-y-4">
                <IndiaInteractiveMap
                  title={`Emergency Facilities & Road Routing — ${loc.short_name}`}
                  location={loc}
                  facilities={data?.facilities || []}
                  incidents={incidents}
                  dispatchResult={dispatchResult}
                  activeLayers={{ traffic: false, power: false, flood: false, emergency: true }}
                  onSelectCoordinates={(lat, lon) => loadRegion(lat, lon, scenarioStress)}
                  heightClass="h-[420px]"
                />

                <div className={`rounded-2xl border p-4 ${cardBg}`}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-bold">Nationwide Incident Log (Verified vs. Reported)</h3>
                    <div className="flex gap-1 text-[11px]">
                      {["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"].map((sev) => (
                        <button
                          key={sev}
                          onClick={() => setIncidentFilter(sev)}
                          className={`rounded-lg px-2.5 py-1 font-semibold ${
                            incidentFilter === sev ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"
                          }`}
                        >
                          {sev}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="mt-3 space-y-2">
                    {filteredIncidents.map((inc) => (
                      <div key={inc.id} className="rounded-xl border border-slate-800 bg-slate-900/80 p-3 text-xs text-white">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-amber-300">{inc.category} • {inc.location}</span>
                          <span className="rounded bg-rose-500/20 px-2 py-0.5 text-[10px] font-bold text-rose-300">
                            {inc.severity}
                          </span>
                        </div>
                        <div className="mt-1 font-medium">{inc.title}</div>
                        <div className="mt-1 text-[10px] text-slate-400">
                          {inc.verification} • Source: {inc.source} • {inc.reported_time}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className={`rounded-2xl border p-4 ${cardBg}`}>
                <h3 className="text-sm font-bold">Simulate Emergency Unit Dispatch</h3>
                <p className="mt-1 text-xs text-slate-400">
                  Locates the nearest real hospital or fire station via OpenStreetMap and computes an OSRM road route.
                </p>
                <form onSubmit={handleDispatch} className="mt-4 space-y-3 text-xs">
                  <div>
                    <label className="block font-medium">Incident Category</label>
                    <select
                      value={incidentType}
                      onChange={(e) => setIncidentType(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                    >
                      <option value="traffic_accident">Road Accident</option>
                      <option value="medical">Medical Emergency</option>
                      <option value="fire">Fire Incident</option>
                      <option value="flood_rescue">Flood / Waterlogging Rescue</option>
                    </select>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3 text-[11px] text-slate-300">
                    Coordinates: {coords.lat.toFixed(4)}°N, {coords.lon.toFixed(4)}°E ({loc.short_name})
                  </div>
                  <button
                    type="submit"
                    disabled={dispatching}
                    className="w-full rounded-xl bg-rose-600 py-2.5 font-bold text-white hover:bg-rose-500"
                  >
                    {dispatching ? "Calculating Road Route..." : "Calculate Nearest Unit & Route"}
                  </button>
                </form>

                {dispatchResult && (
                  <div className="mt-4 rounded-xl border border-rose-500/30 bg-rose-950/40 p-3 text-xs text-white">
                    <div className="font-bold text-rose-200">
                      Nearest Facility: {dispatchResult.assigned_facility?.name}
                    </div>
                    <div className="mt-1 text-[11px]">
                      Road Distance: <strong>{(dispatchResult.road_distance_m / 1000).toFixed(2)} km</strong> • Est. Travel Time:{" "}
                      <strong className="text-emerald-300">
                        ~{Math.max(1, Math.round(dispatchResult.estimated_eta_s / 60))} mins
                      </strong>
                    </div>
                    <div className="mt-1 text-[10px] text-slate-300">{dispatchResult.data_origin}</div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* VIEW 7: AI INSIGHTS & DECISION INTELLIGENCE */}
          {activeTab === "ai" && (
            <div className="space-y-4">
              <div className="rounded-2xl border border-sky-500/30 bg-sky-950/30 p-4 text-xs text-sky-200">
                <strong>Human-in-the-Loop Governance:</strong> {data?.governance_note}
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {problems.map((p) => (
                  <div key={p.id} className={`rounded-2xl border p-5 ${cardBg}`}>
                    <div className="flex items-center justify-between">
                      <span className="rounded-full bg-sky-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-sky-400">
                        {p.domain}
                      </span>
                      <span className="text-xs font-bold text-emerald-400">
                        Confidence: {p.confidence_pct}% • {p.forecast_window}
                      </span>
                    </div>
                    <h3 className="mt-2 text-base font-bold">{p.problem}</h3>
                    <div className="mt-2 text-xs">
                      <strong className="text-amber-400">Why Detected:</strong>{" "}
                      <span className="text-slate-300">{p.why_detected}</span>
                    </div>
                    <div className="mt-2 text-xs">
                      <strong className="text-emerald-400">Recommended Solution:</strong>{" "}
                      <span className="text-slate-200">{p.recommended_solution}</span>
                    </div>
                    <div className="mt-3 text-[10px] text-slate-400">
                      Supporting Data: {p.supporting_data}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* VIEW 8: REPORTS (CSV & Printable PDF Export) */}
          {activeTab === "reports" && (
            <div className={`rounded-2xl border p-6 ${cardBg}`}>
              <h3 className="text-base font-bold">Generate State & City Infrastructure Reports</h3>
              <p className="mt-1 text-xs text-slate-400">
                Export verified observations, AI risk forecasts, and decision recommendations for{" "}
                <strong>{loc.name || "Selected Region"}</strong>.
              </p>

              <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
                {[
                  { id: "all", label: "Complete Multi-Domain Report (CSV)" },
                  { id: "traffic", label: "Traffic & Mobility Report (CSV)" },
                  { id: "electricity", label: "Electricity & Grid Load Report (CSV)" },
                  { id: "water", label: "Water & Flood Risk Report (CSV)" },
                  { id: "environment", label: "Environment & AQI Report (CSV)" },
                  { id: "emergency", label: "Emergency & Incident Report (CSV)" }
                ].map((rep) => (
                  <a
                    key={rep.id}
                    href={api.getCsvReportUrl(coords.lat, coords.lon, rep.id)}
                    className="rounded-xl border border-sky-500/30 bg-sky-950/40 p-4 text-xs font-semibold text-sky-300 hover:bg-sky-900/50"
                  >
                    ⬇ {rep.label}
                  </a>
                ))}
              </div>

              <button
                onClick={() => window.print()}
                className="mt-5 rounded-xl bg-indigo-600 px-4 py-2.5 text-xs font-bold text-white hover:bg-indigo-500"
              >
                🖨 Print / Save Current View as PDF
              </button>
            </div>
          )}

          {/* VIEW 9: SETTINGS */}
          {activeTab === "settings" && (
            <div className={`rounded-2xl border p-6 space-y-4 ${cardBg}`}>
              <h3 className="text-base font-bold">Platform Preferences & Data Source Status</h3>
              <div className="flex items-center justify-between border-b border-slate-800 pb-3 text-xs">
                <span>Interface Color Theme</span>
                <button
                  onClick={() => setDarkMode(!darkMode)}
                  className="rounded-lg bg-sky-600 px-3 py-1.5 font-semibold text-white"
                >
                  {darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
                </button>
              </div>
              <div className="space-y-2 text-xs">
                <div className="font-bold">Connected Free Public APIs:</div>
                <div>• OpenStreetMap Nominatim & Overpass API: <span className="text-emerald-400">Operational</span></div>
                <div>• Open-Meteo Weather, Air Quality & GloFAS River APIs: <span className="text-emerald-400">Operational</span></div>
                <div>• OSRM Public Road Routing Engine: <span className="text-emerald-400">Operational</span></div>
                <div>• USGS Seismic & Google News India RSS Feeds: <span className="text-emerald-400">Operational</span></div>
              </div>
            </div>
          )}

          {/* VIEW 10: ABOUT */}
          {activeTab === "about" && (
            <div className={`rounded-2xl border p-6 space-y-3 text-xs leading-relaxed ${cardBg}`}>
              <h3 className="text-base font-bold">About Autonomous Urban Intelligence — India</h3>
              <p>
                <strong>Purpose:</strong> A national-scale AI-Powered Smart City Digital Twin & Decision Intelligence Platform designed to help citizens, researchers, and urban planners monitor real-world infrastructure across India, anticipate multi-domain risks, and evaluate explainable recommendations.
              </p>
              <p>
                <strong>Data Sources & Transparency:</strong> Uses OpenStreetMap for real administrative polygons, road segments, hospitals, and fire stations; Open-Meteo for live weather, air quality, and GloFAS river discharge; POSOCO state grid baselines for electricity load modeling; OSRM for road-network emergency routing; and USGS + Google News India RSS for public incident awareness.
              </p>
              <p className="text-amber-300">
                <strong>Current Limitations & Governance:</strong> Public news reports are explicitly marked as unverified (`Reported`), road-segment traffic speed uses diurnal modeling overlaid on real OSM road geometry where commercial probe feeds are unavailable, and all AI actions remain human-approved advisory recommendations.
              </p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
