import React from "react";

const MENU_ITEMS = [
  { id: "dashboard", label: "Overview Dashboard", icon: "🌐" },
  { id: "traffic", label: "Traffic Management", icon: "🚗" },
  { id: "electricity", label: "Electricity & Power", icon: "⚡" },
  { id: "flood", label: "Water & Flood Risk", icon: "🌊" },
  { id: "environment", label: "Environment & AQI", icon: "🌿" },
  { id: "emergency", label: "Emergency & Routing", icon: "🚨" },
  { id: "ai", label: "Live AI Insights", icon: "🧠" },
  { id: "reports", label: "AI Reports & Export", icon: "📄" },
  { id: "settings", label: "System Settings", icon: "⚙️" },
  { id: "about", label: "Platform & Sources", icon: "ℹ️" }
];

export default function Sidebar({ activeTab, setActiveTab, darkMode }) {
  return (
    <aside
      className={`w-full lg:w-64 shrink-0 border-b lg:border-b-0 lg:border-r p-4 flex flex-col justify-between transition-colors ${
        darkMode
          ? "border-slate-800 bg-[#080f24] text-slate-200"
          : "border-slate-300 bg-white text-slate-900 shadow-sm"
      }`}
    >
      <div>
        <div className="mb-5 flex items-center gap-2.5 px-1">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-600 text-lg font-bold text-white shadow">
            🇮🇳
          </div>
          <div>
            <div className="text-sm font-extrabold tracking-tight">Urban Intelligence</div>
            <div className={`text-[10px] font-semibold ${darkMode ? "text-sky-400" : "text-sky-700"}`}>
              India National Twin v5.0
            </div>
          </div>
        </div>

        <nav className="grid grid-cols-2 gap-1.5 sm:grid-cols-3 lg:grid-cols-1">
          {MENU_ITEMS.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-xs font-semibold transition ${
                  active
                    ? "bg-sky-600 text-white shadow-sm"
                    : darkMode
                    ? "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                    : "text-slate-800 hover:bg-slate-200/80 hover:text-slate-950"
                }`}
              >
                <span>{item.icon}</span>
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div
        className={`mt-6 hidden lg:block rounded-xl border p-3 text-[11px] ${
          darkMode
            ? "border-slate-800 bg-slate-900/80 text-slate-300"
            : "border-slate-300 bg-slate-100 text-slate-800"
        }`}
      >
        <div className="font-bold text-emerald-500">● Live Telemetry Active</div>
        <div className="mt-1 opacity-85">
          OSM Overpass • Open-Meteo • GloFAS • Sentinel-2 • OSRM
        </div>
      </div>
    </aside>
  );
}
