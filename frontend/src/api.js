const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json();
}

export const api = {
  getNationalOverview: () => request("/api/v1/india/national-overview"),
  searchIndia: (q, limit = 8) =>
    request(`/api/v1/india/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  analyzeIndiaLocation: (lat, lon, scenarioStress = "normal") =>
    request(
      `/api/v1/india/analyze?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}&scenario_stress=${encodeURIComponent(scenarioStress)}`
    ),
  analyzeDrawnArea: (polygonCoords, scenarioStress = "normal") =>
    request("/api/v1/india/analyze-area", {
      method: "POST",
      body: JSON.stringify({
        polygon_coords: polygonCoords,
        scenario_stress: scenarioStress
      })
    }),
  dispatchIndiaEmergency: (payload) =>
    request("/api/v1/india/dispatch", {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  calculateRoadRoute: (payload) =>
    request("/api/v1/india/route", {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  getAiBriefReport: (lat, lon) =>
    request(`/api/v1/india/report.md?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`),
  getCsvReportUrl: (lat, lon, domain = "all") =>
    `${API_BASE}/api/v1/india/report.csv?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}&domain=${encodeURIComponent(domain)}`
};
