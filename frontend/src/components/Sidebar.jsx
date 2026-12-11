import React from "react";

export const SIDEBAR_SECTIONS = [
  { id: "dashboard", label: "Overview Dashboard", icon: "⊞" },
  { id: "traffic", label: "Traffic Management", icon: "🚗" },
  { id: "electricity", label: "Electricity & Power", icon: "⚡" },
  { id: "flood", label: "Water & Flood", icon: "🌊" },
  { id: "environment", label: "Environment & AQI", icon: "🌿" },
  { id: "emergency", label: "Emergency Alerts", icon: "🚨" },
  { id: "ai", label: "AI Insights & Solutions", icon: "🧠" },
  { id: "reports", label: "Reports", icon: "📑" },
  { id: "settings", label: "Settings", icon: "⚙️" },
  { id: "about", label: "About", icon: "ℹ️" }
];

export default function Sidebar({ activeTab, setActiveTab, darkMode }) {
  return (
    <aside
      className={`flex w-full flex-col justify-between border-b p-4 lg:min-h-screen lg:w-64 lg:border-b-0 lg:border-r ${
        darkMode
          ? "border-slate-800 bg-[#081026] text-slate-100"
          : "border-slate-200 bg-white text-slate-800"
      }`}
    >
      <div>
        <div className="flex items-center gap-3 px-2 py-1.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-indigo-600 text-sm font-extrabold text-white shadow-md">
            🇮🇳
          </div>
          <div>
            <div className="text-sm font-bold leading-tight">
              AI National Smart City
            </div>
            <div className="text-[11px] font-semibold text-sky-400">
              India Digital Twin v3.0
            </div>
          </div>
        </div>

        <nav className="mt-5 grid grid-cols-2 gap-1 sm:grid-cols-5 lg:grid-cols-1">
          {SIDEBAR_SECTIONS.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs font-medium transition ${
                  active
                    ? "bg-gradient-to-r from-sky-600 to-blue-600 text-white shadow-md shadow-sky-600/25"
                    : darkMode
                    ? "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <span className="text-sm">{item.icon}</span>
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="mt-6 hidden rounded-2xl border border-sky-500/25 bg-gradient-to-br from-sky-950 via-indigo-950 to-slate-900 p-4 text-white lg:block">
        <div className="text-xs font-bold">Smart Cities. Stronger India.</div>
        <p className="mt-1 text-[11px] leading-relaxed text-slate-300">
          Transparent national monitoring across all 28 States & 8 Union Territories with verified provenance.
        </p>
      </div>
    </aside>
  );
}
