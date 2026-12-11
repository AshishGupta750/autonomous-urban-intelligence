const API_BASE = import.meta.env.VITE_API_BASE || "";

export function getWebSocketUrl() {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws/urban-stream`;
}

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
  searchIndia: (q, limit = 8) =>
    request(`/api/v1/india/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  analyzeIndiaLocation: (lat, lon, scenarioStress = "normal") =>
    request(
      `/api/v1/india/analyze?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}&scenario_stress=${encodeURIComponent(scenarioStress)}`
    ),
  dispatchIndiaEmergency: (payload) =>
    request("/api/v1/india/dispatch", {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  getCsvReportUrl: (lat, lon, domain = "all") =>
    `${API_BASE}/api/v1/india/report.csv?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}&domain=${encodeURIComponent(domain)}`
};
