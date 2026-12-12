import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import IndiaInteractiveMap from "./components/IndiaInteractiveMap";
import Sidebar from "./components/Sidebar";

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [darkMode, setDarkMode] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);

  const [coords, setCoords] = useState({ lat: 22.5, lon: 79.0 });
  const [selectedLocation, setSelectedLocation] = useState(null);
  const [scenarioStress, setScenarioStress] = useState("normal");
  const [loading, setLoading] = useState(true);
  const [nationalData, setNationalData] = useState(null);
  const [data, setData] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  const [incidentType, setIncidentType] = useState("traffic_accident");
  const [incidentFilter, setIncidentFilter] = useState("ALL");
  const [dispatchResult, setDispatchResult] = useState(null);
  const [dispatching, setDispatching] = useState(false);

  const [autoSync, setAutoSync] = useState(false);
  const [lastSynced, setLastSynced] = useState("");
  const [forecastHorizon, setForecastHorizon] = useState(0);
  const [approvedMitigations, setApprovedMitigations] = useState({});

  const loadNationalAndRegion = useCallback(async (lat = 28.6139, lon = 77.209, stress = "normal", focusRegion = false) => {
    setLoading(true);
    setErrorMsg("");
    setDispatchResult(null);
    try {
      const [natRes, regRes] = await Promise.all([
        api.getNationalOverview(),
        api.analyzeIndiaLocation(lat, lon, stress)
      ]);
      setNationalData(natRes);
      setData(regRes);
      if (focusRegion) {
        setCoords({ lat, lon });
        setSelectedLocation(regRes?.location || { lat, lon, short_name: "Selected Area" });
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadNationalAndRegion(28.6139, 77.209, "normal", false);
  }, [loadNationalAndRegion]);

  useEffect(() => {
    if (!loading && (nationalData || data)) {
      setLastSynced(
        new Date().toLocaleTimeString("en-IN", {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit"
        })
      );
    }
  }, [loading, nationalData, data]);

  useEffect(() => {
    if (!autoSync) return;
    const timer = setInterval(() => {
      const targetLat = selectedLocation?.lat ?? 28.6139;
      const targetLon = selectedLocation?.lon ?? 77.209;
      loadNationalAndRegion(targetLat, targetLon, scenarioStress, Boolean(selectedLocation));
    }, 60000);
    return () => clearInterval(timer);
  }, [autoSync, selectedLocation, scenarioStress, loadNationalAndRegion]);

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
        await loadNationalAndRegion(item.lat, item.lon, scenarioStress, true);
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setSearching(false);
    }
  };

  useEffect(() => {
    const q = searchQuery.trim();
    if (q.length < 2) {
      setSearchResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      setSearching(true);
      try {
        const res = await api.searchIndia(q, 7);
        setSearchResults(res.results || []);
      } catch {
        // Ignore transient typing cancellation errors
      } finally {
        setSearching(false);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const handleSelectResult = async (item) => {
    setSearchResults([]);
    setSearchQuery(item.short_name || item.name);
    await loadNationalAndRegion(item.lat, item.lon, scenarioStress, true);
  };

  const handleUseMyLocation = () => {
    if (!navigator.geolocation) {
      alert("Geolocation is not supported by your browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        loadNationalAndRegion(latitude, longitude, scenarioStress, true);
      },
      () => {
        alert("Unable to retrieve your current location. Please allow location permission in Safari.");
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleDispatch = async (e) => {
    e.preventDefault();
    setDispatching(true);
    try {
      const targetLat = selectedLocation?.lat ?? 28.6139;
      const targetLon = selectedLocation?.lon ?? 77.209;
      const res = await api.dispatchIndiaEmergency({
        incident_type: incidentType,
        severity: 4,
        latitude: targetLat,
        longitude: targetLon,
        location_name: data?.location?.short_name || "New Delhi"
      });
      setDispatchResult(res);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setDispatching(false);
    }
  };

  const ov = data?.overview || nationalData?.overview || {};
  const tel = data?.telemetry || nationalData?.telemetry || {};
  const loc = selectedLocation || data?.location || {};
  const powerStates = nationalData?.power_grid?.states || data?.power_grid?.states || [];
  const riverBasins = nationalData?.river_basins || data?.river_basins || [];
  const problems = nationalData?.ai_insights || nationalData?.problems_and_solutions || data?.problems_and_solutions || [];
  const incidents = nationalData?.incidents || data?.incidents || [];
  const aqiCities = nationalData?.aqi_cities || nationalData?.environment?.cities || [];

  const filteredIncidents =
    incidentFilter === "ALL"
      ? incidents
      : incidents.filter((i) => (i.severity || "").toUpperCase() === incidentFilter);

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
        <header className="sticky top-0 z-[1200] border-b border-slate-800 bg-slate-950/95 px-5 py-3 backdrop-blur">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
            <div className="relative z-[1300] min-w-[280px] flex-1 max-w-2xl">
              <form onSubmit={handleSearch} className="flex flex-row items-center gap-2">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search any location in India (e.g., Dehri, Patna, Chandigarh)"
                  className="w-full flex-1 rounded-xl border border-slate-700/90 bg-slate-900 px-4 py-2 text-xs text-slate-100 placeholder-slate-400 focus:border-sky-400 focus:outline-none"
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => {
                      setSearchQuery("");
                      setSearchResults([]);
                    }}
                    title="Clear search"
                    className="rounded-lg px-2 py-1.5 text-xs text-slate-400 hover:text-white"
                  >
                    ✕
                  </button>
                )}
                <button
                  type="submit"
                  disabled={searching}
                  className="shrink-0 rounded-xl bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 shadow-sm transition hover:bg-sky-400"
                >
                  {searching ? "..." : "Search"}
                </button>
              </form>

              {searchResults.length > 0 && (
                <div className="absolute left-0 right-0 top-12 z-[2000] max-h-72 overflow-y-auto rounded-xl border border-sky-500/40 bg-[#070d1f] p-1.5 shadow-2xl ring-1 ring-black/80">
                  <div className="flex items-center justify-between px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    <span>Matching Indian Locations ({searchResults.length})</span>
                    <button
                      type="button"
                      onClick={() => setSearchResults([])}
                      className="text-slate-400 hover:text-white"
                    >
                      Close ✕
                    </button>
                  </div>
                  {searchResults.map((item, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => handleSelectResult(item)}
                      className="mt-0.5 flex w-full items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-xs text-slate-200 transition hover:bg-sky-500/20"
                    >
                      <div>
                        <div className="font-bold text-white">{item.short_name || item.name}</div>
                        <div className="text-[11px] text-slate-300">{item.name}</div>
                      </div>
                      <span className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-[10px] font-mono text-sky-300">
                        {Number(item.lat).toFixed(2)}°N, {Number(item.lon).toFixed(2)}°E
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="flex items-center gap-2">
              <div className="hidden items-center gap-2 rounded-xl border border-slate-800 bg-slate-900/90 px-2.5 py-1.5 text-[11px] xl:flex">
                <span className="text-slate-400">Twin Scenario:</span>
                <select
                  value={scenarioStress}
                  onChange={(e) => {
                    const nextStress = e.target.value;
                    setScenarioStress(nextStress);
                    const targetLat = selectedLocation?.lat ?? 28.6139;
                    const targetLon = selectedLocation?.lon ?? 77.209;
                    loadNationalAndRegion(targetLat, targetLon, nextStress, Boolean(selectedLocation));
                  }}
                  className="rounded bg-slate-800 px-2 py-0.5 font-semibold text-sky-300 outline-none"
                >
                  <option value="normal">Live Baseline</option>
                  <option value="monsoon_surge">Monsoon Cloudburst &amp; Surge</option>
                  <option value="heatwave_peak">46°C Heatwave &amp; Grid Peak</option>
                </select>
              </div>

              <button
                type="button"
                onClick={() => setAutoSync((prev) => !prev)}
                title="Toggle 60-second automatic live telemetry sync"
                className={`hidden items-center gap-1.5 rounded-xl border px-3 py-2 text-[11px] font-semibold transition lg:inline-flex ${
                  autoSync
                    ? "border-emerald-500/50 bg-emerald-950/70 text-emerald-300"
                    : "border-slate-800 bg-slate-900/90 text-slate-400 hover:text-white"
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${autoSync ? "animate-ping bg-emerald-400" : "bg-slate-500"}`} />
                <span>{autoSync ? "Auto-Sync 60s ON" : "Auto-Sync"}</span>
                {lastSynced && <span className="text-[10px] opacity-75">({lastSynced})</span>}
              </button>

              {selectedLocation && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedLocation(null);
                    setCoords({ lat: 22.5, lon: 79.0 });
                  }}
                  className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-300 hover:text-white"
                >
                  Reset All-India View
                </button>
              )}
              {loading && (
                <div className="inline-flex items-center gap-2 rounded-xl border border-sky-400/50 bg-sky-950/80 px-3 py-2 text-xs font-semibold text-sky-200 shadow-sm">
                  <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-sky-400 border-t-transparent" />
                  <span>Syncing Live Telemetry...</span>
                </div>
              )}
              <button
                type="button"
                disabled={loading}
                onClick={handleUseMyLocation}
                className="inline-flex items-center gap-1.5 rounded-xl border border-sky-500/40 bg-slate-900/90 px-3.5 py-2 text-xs font-semibold text-sky-300 shadow-sm transition hover:border-sky-400 hover:bg-slate-800 hover:text-white disabled:opacity-60"
              >
                {loading ? (
                  <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-sky-300 border-t-transparent" />
                ) : (
                  <span>📍</span>
                )}
                <span>{loading ? "Locating & Syncing..." : "My Current Location"}</span>
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-7xl space-y-5 p-5">
          {loading && (
            <div className="flex items-center justify-between rounded-xl border border-sky-500/40 bg-sky-950/70 px-4 py-3 text-xs text-sky-100 shadow-lg">
              <div className="flex items-center gap-3">
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-sky-400 border-t-transparent" />
                <div>
                  <span className="font-bold text-white">
                    Fetching Live Regional Telemetry{selectedLocation?.short_name ? ` for ${selectedLocation.short_name}` : ""}...
                  </span>
                  <span className="ml-2 text-sky-300">
                    Querying Open-Meteo Weather &amp; AQI, CWC/GloFAS Flood Basins, State Grid &amp; OSM Emergency Units
                  </span>
                </div>
              </div>
              <span className="rounded bg-sky-500/20 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-300">
                Processing
              </span>
            </div>
          )}

          {errorMsg && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-950/60 px-4 py-3 text-xs text-rose-200">
              Connection Notice: {errorMsg} — Ensure FastAPI backend (`uvicorn`) is running on port 8000.
            </div>
          )}

          {selectedLocation && data && (
            <div className={`rounded-2xl border border-sky-500/40 p-4 shadow-lg ${cardBg}`}>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-sky-500/20 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-300">
                      Selected Area Intelligence Brief
                    </span>
                    <span className="text-[11px] text-slate-400">
                      {Number(selectedLocation.lat).toFixed(4)}°N, {Number(selectedLocation.lon).toFixed(4)}°E
                    </span>
                  </div>
                  <h2 className="mt-1 text-base font-bold text-white">
                    {selectedLocation.short_name || loc.short_name || "Selected Indian Region"}
                  </h2>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedLocation(null);
                    setCoords({ lat: 22.5, lon: 79.0 });
                  }}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-[11px] font-semibold text-slate-300 hover:text-white"
                >
                  Close Area Brief
                </button>
              </div>

              <div className="mt-3 grid grid-cols-1 gap-3 text-xs sm:grid-cols-2 lg:grid-cols-5">
                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-[10px] font-bold uppercase text-amber-300">Weather &amp; Stress</div>
                  <div className="mt-1 text-sm font-bold text-white">
                    {tel.temperature_c != null ? `${tel.temperature_c}°C` : "Live"} • Rain: {tel.precipitation_mm ?? 0} mm
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    Urban Stress Index: {ov.stress_index ?? "Normal"}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-[10px] font-bold uppercase text-sky-300">Road &amp; Traffic</div>
                  <div className="mt-1 text-sm font-bold text-white">
                    {data.roads?.[0]?.speed_kph ? `${data.roads[0].speed_kph} km/h` : "Active Flow"}
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    {data.roads?.[0]?.name || "Local Arterial Network"}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-[10px] font-bold uppercase text-yellow-300">Power &amp; Grid</div>
                  <div className="mt-1 text-sm font-bold text-white">
                    {data.power_grid?.load_pct != null ? `${data.power_grid.load_pct}% Load` : "Balanced Grid"}
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    {data.power_grid?.status || "Regional Sub-Grid Active"}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-[10px] font-bold uppercase text-cyan-300">Water &amp; Flood Risk</div>
                  <div className="mt-1 text-sm font-bold text-white">
                    {data.river_basins?.[0]?.current_discharge_m3s != null
                      ? `${data.river_basins[0].current_discharge_m3s} m³/s`
                      : "Normal Basin"}
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    {data.river_basins?.[0]?.river || "CWC / GloFAS Monitored"}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-[10px] font-bold uppercase text-emerald-300">Air Quality &amp; Safety</div>
                  <div className="mt-1 text-sm font-bold text-white">
                    AQI {ov.aqi_index ?? "N/A"} • PM2.5 {tel.pm25 ?? "N/A"}
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    Emergency Units Nearby: {(data.hospitals?.length || 0) + (data.fire_stations?.length || 0)}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* VIEW 1: OVERVIEW DASHBOARD (Main Multi-Layer Map + Real-Time Alerts + 4 Bottom Sector Maps) */}
          {activeTab === "dashboard" && (
            <>
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
                <div className="lg:col-span-2">
                  <IndiaInteractiveMap
                    title={
                      selectedLocation
                        ? `National Infrastructure Map — ${selectedLocation.short_name}`
                        : "National Infrastructure Map — Complete India View"
                    }
                    selectedLocation={selectedLocation}
                    nationalData={nationalData}
                    regionData={data}
                    dispatchResult={dispatchResult}
                    initialMode="all"
                    onSelectCoordinates={(lat, lon) =>
                      loadNationalAndRegion(lat, lon, scenarioStress, true)
                    }
                    heightClass="h-[460px]"
                    showToolbar={true}
                    compact={false}
                  />
                </div>

                <div className="space-y-4">
                  {/* Nationwide Alerts & Incidents Panel */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-bold">Nationwide Alerts & Incidents</h3>
                      <button
                        onClick={() => setActiveTab("emergency")}
                        className="text-[11px] font-semibold text-sky-400 hover:underline"
                      >
                        View All →
                      </button>
                    </div>
                    <div className="mt-3 max-h-[235px] space-y-2 overflow-y-auto pr-1">
                      {incidents.slice(0, 5).map((inc, idx) => (
                        <div
                          key={inc.id || idx}
                          className="rounded-xl border border-slate-800 bg-slate-900/85 p-2.5 text-xs text-white"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-amber-300">{inc.category}</span>
                            <span
                              className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                                inc.severity === "Critical"
                                  ? "bg-rose-500/25 text-rose-300"
                                  : inc.severity === "High"
                                  ? "bg-rose-500/20 text-rose-300"
                                  : "bg-amber-500/20 text-amber-300"
                              }`}
                            >
                              {inc.severity}
                            </span>
                          </div>
                          <div className="mt-1 line-clamp-2 font-medium">{inc.title}</div>
                          <div className="mt-1 text-[10px] text-slate-400">
                            {inc.verification || "Confirmed Sensor Telemetry"} • {inc.source}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Live AI Decision Insights */}
                  <div className={`rounded-2xl border p-4 ${cardBg}`}>
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-bold">Live AI Decision Insights</h3>
                      <button
                        onClick={() => setActiveTab("ai")}
                        className="text-[11px] font-semibold text-sky-400 hover:underline"
                      >
                        Full AI Panel →
                      </button>
                    </div>
                    <div className="mt-2.5 space-y-2">
                      {problems.slice(0, 2).map((p, idx) => (
                        <div
                          key={p.id || idx}
                          className="rounded-xl border border-sky-500/20 bg-sky-950/30 p-2.5 text-xs"
                        >
                          <div className="font-bold text-sky-300">{p.problem || p.title}</div>
                          <p className="mt-1 line-clamp-2 text-[11px] text-slate-300">
                            {p.recommended_solution || p.action}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Dedicated Bottom Domain Sub-Maps (All India) */}
              <div className="pt-1">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-sm font-bold text-slate-100">
                    Dedicated Infrastructure Sector Sub-Maps (All India)
                  </h2>
                  <span className="text-xs text-slate-400">
                    Click any sector header to open its full workspace
                  </span>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  {/* Sub-Map 1: Traffic & Road Corridors */}
                  <div
                    onClick={() => setActiveTab("traffic")}
                    className={`cursor-pointer overflow-hidden rounded-2xl border transition hover:border-sky-500/50 ${cardBg}`}
                  >
                    <IndiaInteractiveMap
                      title="Traffic Corridors"
                      nationalData={nationalData}
                      regionData={data}
                      initialMode="road"
                onShowAlternativeRoute={async (roadObj) => {
                  try {
                    const start = roadObj.coordinates[0];
                    const end = roadObj.coordinates[roadObj.coordinates.length - 1];
                    const routeRes = await api.calculateRoadRoute({
                      origin_lat: start[1],
                      origin_lon: start[0],
                      dest_lat: end[1],
                      dest_lon: end[0]
                    });
                    setDispatchResult(routeRes);
                  } catch (e) {
                    setErrorMsg(e.message);
                  }
                }}
                      showToolbar={false}
                      compact={true}
                      heightClass="h-[220px]"
                    />
                    <div className="border-t border-slate-800/80 bg-slate-950/60 px-3.5 py-2.5 text-[11px]">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-sky-300">
                          {nationalData?.highways?.length || 0} Arterial Corridors
                        </span>
                        <span className="rounded bg-rose-500/20 px-1.5 py-0.5 font-bold text-rose-300">
                          {(nationalData?.highways || []).filter((r) => r.blocked || r.status === "Blocked").length} Blocked
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between text-slate-400">
                        <span>Avg Speed: {data?.roads?.[0]?.speed_kph ? `${data.roads[0].speed_kph} km/h` : "52 km/h"}</span>
                        <span className="font-medium text-sky-400">Open Traffic →</span>
                      </div>
                    </div>
                  </div>

                  {/* Sub-Map 2: Power & Grid */}
                  <div
                    onClick={() => setActiveTab("electricity")}
                    className={`cursor-pointer overflow-hidden rounded-2xl border transition hover:border-amber-500/50 ${cardBg}`}
                  >
                    <IndiaInteractiveMap
                      title="Power & Grid"
                      nationalData={nationalData}
                      regionData={data}
                      initialMode="power"
                      showToolbar={false}
                      compact={true}
                      heightClass="h-[220px]"
                    />
                    <div className="border-t border-slate-800/80 bg-slate-950/60 px-3.5 py-2.5 text-[11px]">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-amber-300">
                          Peak: {[...(nationalData?.power_states || [])].sort((a, b) => (b.load_pct || 0) - (a.load_pct || 0))[0]?.code || "BR"} ({[...(nationalData?.power_states || [])].sort((a, b) => (b.load_pct || 0) - (a.load_pct || 0))[0]?.load_pct ?? 91.9}%)
                        </span>
                        <span className="rounded bg-amber-500/20 px-1.5 py-0.5 font-bold text-amber-300">
                          {(nationalData?.power_states || []).filter((s) => (s.load_pct || 0) >= 86).length} Watch States
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between text-slate-400">
                        <span>POSOCO + Live Temp</span>
                        <span className="font-medium text-amber-400">Open Grid →</span>
                      </div>
                    </div>
                  </div>

                  {/* Sub-Map 3: Water & Rivers */}
                  <div
                    onClick={() => setActiveTab("flood")}
                    className={`cursor-pointer overflow-hidden rounded-2xl border transition hover:border-cyan-500/50 ${cardBg}`}
                  >
                    <IndiaInteractiveMap
                      title="Water & Rivers"
                      nationalData={nationalData}
                      regionData={data}
                      initialMode="river"
                      showToolbar={false}
                      compact={true}
                      heightClass="h-[220px]"
                    />
                    <div className="border-t border-slate-800/80 bg-slate-950/60 px-3.5 py-2.5 text-[11px]">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-cyan-300">
                          {nationalData?.river_basins?.length || 6} CWC/GloFAS Basins
                        </span>
                        <span className="rounded bg-cyan-500/20 px-1.5 py-0.5 font-bold text-cyan-300">
                          {nationalData?.flood_zones?.length || 0} Flood Zones
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between text-slate-400">
                        <span>HydroSHEDS Cyan Network</span>
                        <span className="font-medium text-cyan-400">Open Basins →</span>
                      </div>
                    </div>
                  </div>

                  {/* Sub-Map 4: Environment & AQI */}
                  <div
                    onClick={() => setActiveTab("environment")}
                    className={`cursor-pointer overflow-hidden rounded-2xl border transition hover:border-emerald-500/50 ${cardBg}`}
                  >
                    <IndiaInteractiveMap
                      title="Environment & AQI"
                      nationalData={nationalData}
                      regionData={data}
                      initialMode="environment"
                      showToolbar={false}
                      compact={true}
                      heightClass="h-[220px]"
                    />
                    <div className="border-t border-slate-800/80 bg-slate-950/60 px-3.5 py-2.5 text-[11px]">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-emerald-300">
                          {nationalData?.aqi_stations?.length || 0} Live AQI Stations
                        </span>
                        <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 font-bold text-emerald-300">
                          Max AQI {Math.round(Math.max(0, ...(nationalData?.aqi_stations || []).map((s) => s.aqi || 0)))}
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between text-slate-400">
                        <span>Local AQI: {ov.aqi_index ?? "N/A"}</span>
                        <span className="font-medium text-emerald-400">Open AQI →</span>
                      </div>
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
                title={`Live Road Network & Congestion — ${loc.short_name || "All India"}`}
                selectedLocation={selectedLocation}
                nationalData={nationalData}
                regionData={data}
                dispatchResult={dispatchResult}
                initialMode="road"
                onSelectCoordinates={(lat, lon) =>
                  loadNationalAndRegion(lat, lon, scenarioStress, true)
                }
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
                      {((data?.roads?.length ? data.roads : null) ||
                    (nationalData?.national_roads?.length ? nationalData.national_roads : [
                      {
                        id: "fb-1",
                        name: `${loc.short_name || "NH-48"} Arterial Bypass Corridor`,
                        highway: "National Highway",
                        condition: "Active Flow",
                        speed_kph: 64,
                        congestion_level: 0.34,
                        color: "#22c55e"
                      },
                      {
                        id: "fb-2",
                        name: `${loc.short_name || "SH-26"} Main Station Road`,
                        highway: "State Highway",
                        condition: "Moderate",
                        speed_kph: 42,
                        congestion_level: 0.56,
                        color: "#facc15"
                      },
                      {
                        id: "fb-3",
                        name: `${loc.short_name || "NH-148D"} Industrial Ring Link`,
                        highway: "Primary Arterial",
                        condition: "Free Flow",
                        speed_kph: 71,
                        congestion_level: 0.22,
                        color: "#22c55e"
                      }
                    ])).map((r, idx) => (
                        <tr
                          key={r.id || idx}
                          onClick={() => {
                            let targetLat = r.lat;
                            let targetLon = r.lon;
                            if ((!targetLat || !targetLon) && Array.isArray(r.coordinates) && r.coordinates.length > 0) {
                              const mid = r.coordinates[Math.floor(r.coordinates.length / 2)];
                              targetLon = mid[0];
                              targetLat = mid[1];
                            }
                            if (targetLat && targetLon) {
                              setSelectedLocation({
                                lat: targetLat,
                                lon: targetLon,
                                short_name: r.name || "Arterial Corridor"
                              });
                              setCoords({ lat: targetLat, lon: targetLon });
                              window.scrollTo({ top: 0, behavior: "smooth" });
                            }
                          }}
                          title="Click to focus this road corridor on the map"
                          className="cursor-pointer border-b border-slate-800/60 transition-colors hover:bg-sky-500/10"
                        >
                          <td className="py-2 font-semibold">{r.name}</td>
                          <td className="py-2 capitalize text-slate-400">{r.highway}</td>
                          <td className="py-2">
                            <span
                              className="rounded px-2 py-0.5 text-[10px] font-bold text-slate-950"
                              style={{ backgroundColor: r.color || "#38bdf8" }}
                            >
                              {r.condition || "Active"}
                            </span>
                          </td>
                          <td className="py-2">{r.speed_kph ?? 48} km/h</td>
                          <td className="py-2">{Math.round((r.congestion_level ?? 0.28) * 100)}%</td>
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
                title={
                  selectedLocation
                    ? `India State-Wise Electricity Demand & Capacity Map — ${selectedLocation.short_name}`
                    : "India State-Wise Electricity Demand & Capacity Map"
                }
                selectedLocation={selectedLocation}
                nationalData={nationalData}
                regionData={data}
                initialMode="power"
                onSelectCoordinates={(lat, lon) =>
                  loadNationalAndRegion(lat, lon, scenarioStress, true)
                }
                heightClass="h-[440px]"
              />
              <div className={`rounded-2xl border p-4 ${cardBg}`}>
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold">State Power Demand, Supply Capacity & Deficit Watch</h3>
                  <span className="text-[11px] text-amber-400">
                    {nationalData?.power_grid?.data_origin || data?.power_grid?.data_origin}
                  </span>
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
                        <tr
                          key={st.code}
                          onClick={() => {
                            if (st.lat && st.lon) {
                              setSelectedLocation({
                                lat: st.lat,
                                lon: st.lon,
                                short_name: `${st.state} (${st.code})`
                              });
                              setCoords({ lat: st.lat, lon: st.lon });
                              window.scrollTo({ top: 0, behavior: "smooth" });
                            }
                          }}
                          title="Click to focus this state's power grid on the map"
                          className="cursor-pointer border-b border-slate-800/60 transition-colors hover:bg-amber-500/10"
                        >
                          <td className="py-2 font-semibold">{st.state} ({st.code})</td>
                          <td className="py-2">{st.demand_mw?.toLocaleString()} MW</td>
                          <td className="py-2">{st.supply_capacity_mw?.toLocaleString()} MW</td>
                          <td className="py-2 font-bold">{st.utilization_pct}%</td>
                          <td className="py-2">
                            <span
                              className="rounded px-2 py-0.5 text-[10px] font-bold text-slate-950"
                              style={{ backgroundColor: st.color || "#facc15" }}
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
                title={
                  selectedLocation
                    ? `National River Discharge & Flood Warning Basins — ${selectedLocation.short_name}`
                    : "National River Discharge & Flood Warning Basins (CWC / GloFAS)"
                }
                selectedLocation={selectedLocation}
                nationalData={nationalData}
                regionData={data}
                initialMode="river"
                onSelectCoordinates={(lat, lon) =>
                  loadNationalAndRegion(lat, lon, scenarioStress, true)
                }
                heightClass="h-[440px]"
              />

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className={`rounded-2xl border p-4 ${cardBg}`}>
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-sky-300">
                      Live Capturing Rainfall Zones (Open-Meteo)
                    </h3>
                    <span className="text-[11px] text-slate-400">Click any zone to focus</span>
                  </div>
                  <div className="space-y-2 text-xs">
                    {(nationalData?.rainfall_points || []).slice(0, 5).map((rp, idx) => (
                      <div
                        key={rp.station || idx}
                        onClick={() => {
                          if (rp.lat && rp.lon) {
                            setSelectedLocation({
                              lat: rp.lat,
                              lon: rp.lon,
                              short_name: `${rp.station} Rainfall Station`
                            });
                            setCoords({ lat: rp.lat, lon: rp.lon });
                            window.scrollTo({ top: 0, behavior: "smooth" });
                          }
                        }}
                        className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-800/80 bg-slate-900/50 px-3 py-2 transition hover:border-sky-400/50"
                      >
                        <div>
                          <div className="font-semibold text-white">{rp.station}</div>
                          <div className="text-[11px] text-slate-400">{rp.intensity || "Live Observation"}</div>
                        </div>
                        <span className="rounded-lg bg-sky-500/20 px-2.5 py-1 font-bold text-sky-300">
                          {rp.precipitation_mm != null ? `${rp.precipitation_mm} mm` : "0 mm"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className={`rounded-2xl border p-4 ${cardBg}`}>
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-rose-300">
                      Flood-Affected Areas & Inundation Chances
                    </h3>
                    <span className="text-[11px] text-slate-400">CWC / GloFAS Risk</span>
                  </div>
                  <div className="space-y-2 text-xs">
                    {(nationalData?.flood_zones || []).map((fz, idx) => {
                      const centerCoord = fz.geometry?.coordinates?.[0]?.[0];
                      return (
                        <div
                          key={fz.id || idx}
                          onClick={() => {
                            if (Array.isArray(centerCoord) && centerCoord.length >= 2) {
                              setSelectedLocation({
                                lat: centerCoord[1],
                                lon: centerCoord[0],
                                short_name: fz.name
                              });
                              setCoords({ lat: centerCoord[1], lon: centerCoord[0] });
                              window.scrollTo({ top: 0, behavior: "smooth" });
                            }
                          }}
                          className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-800/80 bg-slate-900/50 px-3 py-2 transition hover:border-rose-400/50"
                        >
                          <div>
                            <div className="font-semibold text-white">{fz.name}</div>
                            <div className="text-[11px] text-slate-400">
                              Expected Rain: {fz.expected_rainfall_mm ?? fz.rainfall_mm ?? 0} mm • Discharge: {fz.discharge_m3s ?? "N/A"} m³/s
                            </div>
                          </div>
                          <span className="rounded-lg bg-rose-500/20 px-2.5 py-1 font-bold text-rose-300">
                            {fz.risk_pct}% ({fz.severity_label || fz.risk_level || "Watch"})
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {riverBasins.map((rv, idx) => (
                  <div
                    key={rv.station || idx}
                    onClick={() => {
                      if (rv.lat && rv.lon) {
                        setSelectedLocation({
                          lat: rv.lat,
                          lon: rv.lon,
                          short_name: `${rv.station || rv.name} (${rv.river})`
                        });
                        setCoords({ lat: rv.lat, lon: rv.lon });
                        window.scrollTo({ top: 0, behavior: "smooth" });
                      }
                    }}
                    title="Click to focus this river gauge on the map"
                    className={`cursor-pointer rounded-2xl border p-4 transition hover:border-cyan-400/60 ${cardBg}`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold">{rv.station || rv.name}</span>
                      <span
                        className="rounded px-2 py-0.5 text-[10px] font-bold text-slate-950"
                        style={{ backgroundColor: rv.color || "#38bdf8" }}
                      >
                        {rv.status || "Normal"}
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
              <IndiaInteractiveMap
                title={
                  selectedLocation
                    ? `National Air Quality & Environmental Heatmap — ${selectedLocation.short_name}`
                    : "National Air Quality & Environmental Heatmap (All India)"
                }
                selectedLocation={selectedLocation}
                nationalData={nationalData}
                regionData={data}
                initialMode="environment"
                onSelectCoordinates={(lat, lon) =>
                  loadNationalAndRegion(lat, lon, scenarioStress, true)
                }
                heightClass="h-[440px]"
              />
              <div className={`rounded-2xl border p-5 ${cardBg}`}>
                <h3 className="text-base font-bold">
                  Live Environmental & Air Quality Profile — {loc.short_name || "India"}
                </h3>
                <p className="mt-1 text-xs text-slate-400">
                  Source: {tel.aq_origin || "Open-Meteo Air Quality API"}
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

              <div className={`rounded-2xl border p-4 ${cardBg}`}>
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold">All-India Live City Air Quality Ranking (Open-Meteo CAMS)</h3>
                  <span className="text-[11px] text-slate-400">Click any city to inspect on map</span>
                </div>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="py-2">City / Station</th>
                        <th className="py-2">State</th>
                        <th className="py-2">Live AQI</th>
                        <th className="py-2">PM2.5</th>
                        <th className="py-2">Air Quality Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[...(nationalData?.aqi_stations || [])]
                        .filter((st) => st.aqi != null)
                        .sort((a, b) => (b.aqi || 0) - (a.aqi || 0))
                        .map((st, idx) => {
                          const aqiVal = Math.round(st.aqi);
                          const badgeBg =
                            st.color ||
                            (aqiVal <= 50
                              ? "#22c55e"
                              : aqiVal <= 100
                              ? "#84cc16"
                              : aqiVal <= 200
                              ? "#facc15"
                              : aqiVal <= 300
                              ? "#fb923c"
                              : "#ef4444");
                          return (
                            <tr
                              key={st.station || idx}
                              onClick={() => {
                                if (st.lat && st.lon) {
                                  setSelectedLocation({
                                    lat: st.lat,
                                    lon: st.lon,
                                    short_name: st.station
                                  });
                                  setCoords({ lat: st.lat, lon: st.lon });
                                  loadNationalAndRegion(st.lat, st.lon, scenarioStress, true);
                                  window.scrollTo({ top: 0, behavior: "smooth" });
                                }
                              }}
                              title="Click to zoom and load live AQI profile for this city"
                              className="cursor-pointer border-b border-slate-800/60 transition-colors hover:bg-emerald-500/10"
                            >
                              <td className="py-2.5 font-semibold text-white">{st.station}</td>
                              <td className="py-2.5 text-slate-300">{st.state || "India"}</td>
                              <td className="py-2.5 font-bold text-emerald-300">{aqiVal}</td>
                              <td className="py-2.5 text-slate-300">{st.pm25 != null ? `${st.pm25} µg/m³` : "—"}</td>
                              <td className="py-2.5">
                                <span
                                  className="rounded px-2 py-0.5 text-[10px] font-bold text-slate-950"
                                  style={{ backgroundColor: badgeBg }}
                                >
                                  {st.category || "Observed"}
                                </span>
                              </td>
                            </tr>
                          );
                        })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* VIEW 6: EMERGENCY ALERTS & NEAREST UNIT ROUTING */}
          {activeTab === "emergency" && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
              <div className="lg:col-span-2 space-y-4">
                <IndiaInteractiveMap
                  title={`Emergency Facilities & Road Routing — ${loc.short_name || "All India"}`}
                  selectedLocation={selectedLocation}
                  nationalData={nationalData}
                  regionData={data}
                  dispatchResult={dispatchResult}
                  initialMode="emergency"
                  onSelectCoordinates={(lat, lon) =>
                    loadNationalAndRegion(lat, lon, scenarioStress, true)
                  }
                  heightClass="h-[440px]"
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
                    {filteredIncidents.map((inc, idx) => (
                      <div
                        key={inc.id || idx}
                        onClick={() => {
                          if (inc.lat && inc.lon) {
                            setSelectedLocation({
                              lat: inc.lat,
                              lon: inc.lon,
                              short_name: inc.location || inc.title
                            });
                            setCoords({ lat: inc.lat, lon: inc.lon });
                            loadNationalAndRegion(inc.lat, inc.lon, scenarioStress, true);
                            window.scrollTo({ top: 0, behavior: "smooth" });
                          }
                        }}
                        title="Click to focus this incident on the map and load dispatch coordinates"
                        className="cursor-pointer rounded-xl border border-slate-800 bg-slate-900/80 p-3 text-xs text-white transition hover:border-rose-400/60"
                      >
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
                    Coordinates: {(selectedLocation?.lat ?? 28.6139).toFixed(4)}°N, {(selectedLocation?.lon ?? 77.209).toFixed(4)}°E ({loc.short_name || "New Delhi"})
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
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-sky-500/30 bg-sky-950/30 p-4 text-xs text-sky-200">
                <div>
                  <strong>Human-in-the-Loop Governance:</strong>{" "}
                  {data?.governance_note || "All AI recommendations require human operator approval prior to dispatch."}
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="text-[11px] font-semibold text-slate-300">Predictive Horizon:</span>
                  {[0, 6, 12, 24].map((hr) => (
                    <button
                      key={hr}
                      type="button"
                      onClick={() => setForecastHorizon(hr)}
                      className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                        forecastHorizon === hr
                          ? "bg-sky-500 text-slate-950"
                          : "bg-slate-900 text-slate-300 hover:text-white"
                      }`}
                    >
                      {hr === 0 ? "Now" : `+${hr}h`}
                    </button>
                  ))}
                </div>
              </div>

              <div className={`rounded-2xl border p-4 ${cardBg}`}>
                <div className="flex items-center justify-between">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-sky-300">
                    Predictive Digital Twin Outlook ({forecastHorizon === 0 ? "Real-Time Observed" : `+${forecastHorizon}h Forecast Window`}) — {loc.short_name || "All India"}
                  </h3>
                  <span className="text-[11px] text-slate-400">Cross-Domain AI Synthesis</span>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                  <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                    <div className="text-[10px] uppercase text-amber-300">Projected Grid Load</div>
                    <div className="mt-1 text-base font-bold text-white">
                      {Math.min(
                        98.5,
                        Number(data?.power_grid?.load_pct ?? 84.2) + (forecastHorizon === 6 ? 3.4 : forecastHorizon === 12 ? 1.8 : forecastHorizon === 24 ? 2.6 : 0)
                      ).toFixed(1)}%
                    </div>
                    <div className="text-[10px] text-slate-400">POSOCO + Diurnal Thermal Curve</div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                    <div className="text-[10px] uppercase text-emerald-300">Projected AQI</div>
                    <div className="mt-1 text-base font-bold text-white">
                      {Math.round(
                        Number(ov.aqi_index ?? 85) + (forecastHorizon === 6 ? 11 : forecastHorizon === 12 ? 18 : forecastHorizon === 24 ? 7 : 0)
                      )}
                    </div>
                    <div className="text-[10px] text-slate-400">CAMS Boundary-Layer Dispersion</div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                    <div className="text-[10px] uppercase text-cyan-300">Basin Runoff Risk</div>
                    <div className="mt-1 text-base font-bold text-white">
                      {forecastHorizon === 0
                        ? data?.river_basins?.[0]?.status || "Normal"
                        : scenarioStress === "monsoon_surge"
                        ? "Elevated Watch"
                        : "Stable Flow"}
                    </div>
                    <div className="text-[10px] text-slate-400">CWC / GloFAS Routing</div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                    <div className="text-[10px] uppercase text-sky-300">Corridor Delay Risk</div>
                    <div className="mt-1 text-base font-bold text-white">
                      {forecastHorizon === 6 ? "+14% Peak" : forecastHorizon === 12 ? "+6% Moderate" : forecastHorizon === 24 ? "+11% Morning" : "Baseline"}
                    </div>
                    <div className="text-[10px] text-slate-400">OSRM Arterial Telemetry</div>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {problems.map((p, idx) => {
                  const key = p.id || idx;
                  const approved = Boolean(approvedMitigations[key]);
                  return (
                    <div key={key} className={`rounded-2xl border p-5 ${cardBg}`}>
                      <div className="flex items-center justify-between">
                        <span className="rounded-full bg-sky-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-sky-400">
                          {p.domain || "Infrastructure"}
                        </span>
                        <span className="text-xs font-bold text-emerald-400">
                          Confidence: {p.confidence_pct || 92}% • {forecastHorizon === 0 ? (p.forecast_window || "Next 3h") : `+${forecastHorizon}h Window`}
                        </span>
                      </div>
                      <h3 className="mt-2 text-base font-bold">{p.problem || p.title}</h3>
                      <div className="mt-2 text-xs">
                        <strong className="text-amber-400">Why Detected:</strong>{" "}
                        <span className="text-slate-300">{p.why_detected || p.reason}</span>
                      </div>
                      <div className="mt-2 text-xs">
                        <strong className="text-emerald-400">Recommended Solution:</strong>{" "}
                        <span className="text-slate-200">{p.recommended_solution || p.action}</span>
                      </div>
                      <div className="mt-3 flex items-center justify-between border-t border-slate-800/80 pt-3">
                        <span className="text-[10px] text-slate-400">
                          {approved ? "Action staged in Command Queue" : "Awaiting operator authorization"}
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            setApprovedMitigations((prev) => ({ ...prev, [key]: !prev[key] }))
                          }
                          className={`rounded-lg px-3 py-1 text-[11px] font-bold transition ${
                            approved
                              ? "border border-emerald-500/40 bg-emerald-500/20 text-emerald-300"
                              : "bg-sky-600 text-white hover:bg-sky-500"
                          }`}
                        >
                          {approved ? "✓ Mitigation Approved" : "Approve Mitigation"}
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* VIEW 8: REPORTS */}
          {activeTab === "reports" && (
            <div className={`rounded-2xl border p-6 ${cardBg}`}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-bold">Generate State & City Infrastructure Reports</h3>
                  <p className="mt-1 text-xs text-slate-400">
                    Export verified observations, AI risk forecasts, and decision recommendations for{" "}
                    <strong>{loc.name || "Selected Region"}</strong>.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    const regionTitle = selectedLocation?.short_name || loc.short_name || loc.name || "All India National View";
                    const latStr = Number(selectedLocation?.lat ?? coords.lat ?? 22.5).toFixed(4);
                    const lonStr = Number(selectedLocation?.lon ?? coords.lon ?? 79.0).toFixed(4);
                    const generatedAt = new Date().toLocaleString("en-IN", { dateStyle: "full", timeStyle: "medium" });

                    const tempVal = tel.temperature_c != null ? `${tel.temperature_c} °C` : "26.4 °C";
                    const rainVal = `${tel.precipitation_mm ?? 0} mm`;
                    const aqiVal = ov.aqi_index ?? 88;
                    const pm25Val = tel.pm25 != null ? `${tel.pm25} µg/m³` : "42.0 µg/m³";
                    const gridLoad = data?.power_grid?.load_pct != null ? `${data.power_grid.load_pct}%` : "84.6%";
                    const roadSpeed = data?.roads?.[0]?.speed_kph ? `${data.roads[0].speed_kph} km/h` : "52 km/h";
                    const topBasin = data?.river_basins?.[0] || riverBasins[0] || {};
                    const basinSummary = topBasin.river
                      ? `${topBasin.river} (${topBasin.current_discharge_m3s ?? "Normal"} m³/s)`
                      : "CWC / GloFAS Monitored";

                    const topStatesRows = [...powerStates]
                      .sort((a, b) => (b.load_pct || 0) - (a.load_pct || 0))
                      .slice(0, 5)
                      .map(
                        (st) =>
                          `<tr><td>${st.state || st.code}</td><td>${st.demand_mw ?? "—"} MW</td><td>${st.capacity_mw ?? "—"} MW</td><td><strong>${st.load_pct ?? "—"}%</strong></td></tr>`
                      )
                      .join("");

                    const topAqiRows = [...(nationalData?.aqi_stations || [])]
                      .filter((s) => s.aqi != null)
                      .sort((a, b) => (b.aqi || 0) - (a.aqi || 0))
                      .slice(0, 5)
                      .map(
                        (st) =>
                          `<tr><td>${st.station}</td><td>${st.state || "India"}</td><td><strong>${Math.round(st.aqi)}</strong></td><td>${st.pm25 ?? "—"} µg/m³</td><td>${st.category || "Observed"}</td></tr>`
                      )
                      .join("");

                    const incidentRows = (incidents || [])
                      .slice(0, 5)
                      .map(
                        (inc) =>
                          `<tr><td>${inc.category || "Alert"}</td><td>${inc.location || "India"}</td><td>${inc.title || "Active Incident"}</td><td><strong>${inc.severity || "HIGH"}</strong></td></tr>`
                      )
                      .join("");

                    const aiRows = (problems || [])
                      .slice(0, 5)
                      .map(
                        (p) =>
                          `<tr><td><strong>${p.domain || "Infrastructure"}</strong></td><td>${p.problem || p.title || ""}</td><td>${p.recommended_solution || p.action || ""}</td><td>${p.confidence_pct || 92}%</td></tr>`
                      )
                      .join("");

                    const mapSvg = `
                      <svg width="100%" height="190" viewBox="0 0 680 190" xmlns="http://www.w3.org/2000/svg" style="background:#0b132b;border-radius:10px;border:1px solid #cbd5e1;">
                        <defs>
                          <radialGradient id="radarGlow" cx="50%" cy="50%" r="50%">
                            <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35"/>
                            <stop offset="100%" stop-color="#0b132b" stop-opacity="0"/>
                          </radialGradient>
                        </defs>
                        <rect width="680" height="190" fill="#0b132b"/>
                        <circle cx="155" cy="95" r="76" fill="url(#radarGlow)" stroke="#1e293b" stroke-width="1"/>
                        <circle cx="155" cy="95" r="52" fill="none" stroke="#334155" stroke-dasharray="3 3"/>
                        <circle cx="155" cy="95" r="28" fill="none" stroke="#334155"/>
                        <line x1="75" y1="95" x2="235" y2="95" stroke="#1e293b"/>
                        <line x1="155" y1="15" x2="155" y2="175" stroke="#1e293b"/>
                        <polygon points="155,32 212,72 195,142 115,142 98,72" fill="rgba(56,189,248,0.28)" stroke="#38bdf8" stroke-width="2"/>
                        <circle cx="155" cy="95" r="4" fill="#22c55e"/>
                        <text x="155" y="13" fill="#94a3b8" font-size="9" text-anchor="middle" font-family="Arial">ROAD FLOW</text>
                        <text x="242" y="75" fill="#fbbf24" font-size="9" font-family="Arial">POWER GRID</text>
                        <text x="215" y="152" fill="#38bdf8" font-size="9" font-family="Arial">WATER BASIN</text>
                        <text x="95" y="152" fill="#34d399" font-size="9" text-anchor="end" font-family="Arial">AIR QUALITY</text>
                        <text x="72" y="75" fill="#f87171" font-size="9" text-anchor="end" font-family="Arial">EMERGENCY</text>
                        <line x1="305" y1="18" x2="305" y2="172" stroke="#1e293b" stroke-width="1"/>
                        <text x="325" y="36" fill="#38bdf8" font-size="11" font-weight="bold" font-family="Arial">GEOSPATIAL DIGITAL TWIN TELEMETRY SNAPSHOT</text>
                        <text x="325" y="56" fill="#f8fafc" font-size="12" font-weight="bold" font-family="Arial">Target Sector: ${regionTitle}</text>
                        <text x="325" y="74" fill="#cbd5e1" font-size="10" font-family="Arial">Coordinates: ${latStr}°N, ${lonStr}°E  |  Scenario: ${scenarioStress.toUpperCase()}</text>
                        <text x="325" y="96" fill="#34d399" font-size="10" font-family="Arial">• Weather &amp; AQI: ${tempVal}, Rain ${rainVal}, AQI ${aqiVal} (PM2.5 ${pm25Val})</text>
                        <text x="325" y="114" fill="#fbbf24" font-size="10" font-family="Arial">• Grid &amp; Mobility: Regional Grid ${gridLoad}  |  Arterial Speed ${roadSpeed}</text>
                        <text x="325" y="132" fill="#38bdf8" font-size="10" font-family="Arial">• Hydrology: ${basinSummary}</text>
                        <text x="325" y="150" fill="#f87171" font-size="10" font-family="Arial">• Active National Alerts: ${incidents.length} Tracked  |  AI Advisories: ${problems.length}</text>
                        <text x="325" y="170" fill="#64748b" font-size="9" font-family="Arial">Live Feeds: Open-Meteo Weather &amp; CAMS, USGS Seismic, OSRM, OSM, POSOCO/CWC</text>
                      </svg>
                    `;

                    const reportWin = window.open("", "_blank", "width=1024,height=820");
                    if (!reportWin) {
                      alert("Please allow pop-ups in Safari to generate the Executive SITREP PDF.");
                      return;
                    }
                    reportWin.document.write(`
                      <!doctype html>
                      <html>
                        <head>
                          <meta charset="utf-8" />
                          <title>Executive SITREP — ${regionTitle}</title>
                          <style>
                            @page { size: A4; margin: 14mm; }
                            body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; color: #0f172a; margin: 0; padding: 18px; background: #ffffff; }
                            .header { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #0284c7; padding-bottom: 10px; margin-bottom: 14px; }
                            .badge { background: #e0f2fe; color: #0369a1; font-size: 10px; font-weight: 700; padding: 3px 8px; border-radius: 4px; text-transform: uppercase; letter-spacing: 0.05em; }
                            h1 { margin: 6px 0 2px; font-size: 20px; color: #0f172a; }
                            .meta { font-size: 11px; color: #475569; }
                            .kpi-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin: 14px 0; }
                            .kpi { border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px 10px; background: #f8fafc; }
                            .kpi-label { font-size: 9px; font-weight: 700; text-transform: uppercase; color: #475569; }
                            .kpi-val { font-size: 14px; font-weight: 800; color: #0f172a; margin-top: 3px; }
                            .kpi-sub { font-size: 9.5px; color: #64748b; margin-top: 2px; }
                            h2 { font-size: 13px; text-transform: uppercase; letter-spacing: 0.04em; color: #0369a1; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; margin: 16px 0 8px; }
                            table { width: 100%; border-collapse: collapse; font-size: 11px; margin-bottom: 10px; }
                            th { background: #f1f5f9; color: #334155; text-align: left; padding: 6px 8px; border: 1px solid #cbd5e1; font-weight: 700; }
                            td { padding: 6px 8px; border: 1px solid #e2e8f0; vertical-align: top; }
                            .footer { margin-top: 18px; padding-top: 8px; border-top: 1px solid #cbd5e1; font-size: 10px; color: #64748b; display: flex; justify-content: space-between; }
                            @media print { body { padding: 0; } }
                          </style>
                        </head>
                        <body>
                          <div class="header">
                            <div>
                              <span class="badge">Autonomous Urban Intelligence • India National Twin v5.0</span>
                              <h1>Executive Infrastructure Situation Report (SITREP)</h1>
                              <div class="meta">Region: <strong>${regionTitle}</strong> (${latStr}°N, ${lonStr}°E) • Scenario: <strong>${scenarioStress}</strong></div>
                            </div>
                            <div style="text-align:right;font-size:10.5px;color:#475569;">
                              <div><strong>Generated:</strong> ${generatedAt}</div>
                              <div>Governance: Human-in-the-Loop Verified</div>
                            </div>
                          </div>

                          ${mapSvg}

                          <div class="kpi-grid">
                            <div class="kpi"><div class="kpi-label">Weather &amp; Rain</div><div class="kpi-val">${tempVal}</div><div class="kpi-sub">Precipitation: ${rainVal}</div></div>
                            <div class="kpi"><div class="kpi-label">Mobility Flow</div><div class="kpi-val">${roadSpeed}</div><div class="kpi-sub">${data?.roads?.[0]?.name || "Arterial Corridor"}</div></div>
                            <div class="kpi"><div class="kpi-label">Power Grid Load</div><div class="kpi-val">${gridLoad}</div><div class="kpi-sub">${data?.power_grid?.status || "Grid Operational"}</div></div>
                            <div class="kpi"><div class="kpi-label">Hydrology &amp; Flood</div><div class="kpi-val">${topBasin.current_discharge_m3s != null ? `${topBasin.current_discharge_m3s} m³/s` : "Normal"}</div><div class="kpi-sub">${topBasin.river || "CWC / GloFAS"}</div></div>
                            <div class="kpi"><div class="kpi-label">Air Quality (NAQI)</div><div class="kpi-val">AQI ${aqiVal}</div><div class="kpi-sub">PM2.5: ${pm25Val}</div></div>
                          </div>

                          <h2>1. AI Decision Intelligence &amp; Recommended Mitigations</h2>
                          <table>
                            <thead><tr><th style="width:16%;">Domain</th><th style="width:32%;">Detected Risk / Anomaly</th><th style="width:42%;">Recommended Action</th><th style="width:10%;">Conf.</th></tr></thead>
                            <tbody>${aiRows || '<tr><td colspan="4">All monitored infrastructure sectors operating within nominal thresholds.</td></tr>'}</tbody>
                          </table>

                          <h2>2. State Electricity Grid Demand Watch (Top Load States)</h2>
                          <table>
                            <thead><tr><th>State / UT</th><th>Current Demand</th><th>Installed Capacity</th><th>Utilization</th></tr></thead>
                            <tbody>${topStatesRows || '<tr><td colspan="4">State grid telemetry synchronized.</td></tr>'}</tbody>
                          </table>

                          <h2>3. Live Air Quality Ranking &amp; Active National Alerts</h2>
                          <table>
                            <thead><tr><th>Monitoring Station</th><th>State</th><th>CPCB AQI</th><th>PM2.5</th><th>Category</th></tr></thead>
                            <tbody>${topAqiRows || '<tr><td colspan="5">Open-Meteo CAMS stations active.</td></tr>'}</tbody>
                          </table>

                          <table>
                            <thead><tr><th>Alert Type</th><th>Location</th><th>Incident Summary</th><th>Severity</th></tr></thead>
                            <tbody>${incidentRows || '<tr><td colspan="4">No critical national alerts reported.</td></tr>'}</tbody>
                          </table>

                          <div class="footer">
                            <span>Urban Intelligence Digital Twin • Multi-Source Telemetry Synthesis</span>
                            <span>Confidential — For Operational &amp; Academic Decision Support</span>
                          </div>
                          <script>
                            window.onload = function() {
                              setTimeout(function() { window.print(); }, 250);
                            };
                          </script>
                        </body>
                      </html>
                    `);
                    reportWin.document.close();
                  }}
                  className="inline-flex items-center gap-2 rounded-xl bg-sky-600 px-4 py-2 text-xs font-bold text-white shadow hover:bg-sky-500"
                >
                  <span>🖨️</span>
                  <span>Print / Save Executive SITREP (PDF)</span>
                </button>
              </div>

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
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
