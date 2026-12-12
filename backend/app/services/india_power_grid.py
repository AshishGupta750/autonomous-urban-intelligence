import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import httpx

_POWER_CACHE: Dict[str, Tuple[float, Any]] = {}

INDIA_TRANSMISSION_CORRIDORS: List[Dict[str, Any]] = [
    {"id": "HVDC-1", "name": "±800 kV Champa – Kurukshetra HVDC Bipole", "voltage": "800 kV HVDC", "region": "WR–NR Interconnector", "capacity_mw": 6000, "points": [[82.68, 22.03], [79.98, 23.18], [78.01, 27.18], [76.88, 29.97]]},
    {"id": "HVDC-2", "name": "±800 kV Raigarh – Pugalur HVDC Bipole", "voltage": "800 kV HVDC", "region": "WR–SR Interconnector", "capacity_mw": 6000, "points": [[83.40, 21.90], [79.09, 21.15], [78.49, 17.39], [77.00, 11.05]]},
    {"id": "HVDC-3", "name": "±800 kV Biswanath Chariali – Alipurduar – Agra HVDC", "voltage": "800 kV HVDC", "region": "NER–ER–NR Multi-Terminal", "capacity_mw": 6000, "points": [[93.15, 26.73], [89.53, 26.49], [85.14, 25.59], [80.95, 26.85], [78.01, 27.18]]},
    {"id": "HVDC-4", "name": "±500 kV Talcher – Kolar HVDC Link", "voltage": "500 kV HVDC", "region": "ER–SR Interconnector", "capacity_mw": 2500, "points": [[85.21, 20.95], [83.22, 17.69], [80.65, 16.51], [78.13, 13.14]]},
    {"id": "765-1", "name": "765 kV D/C Warora – Warangal – Hyderabad – Kurnool", "voltage": "765 kV AC", "region": "WR–SR Corridor", "capacity_mw": 4200, "points": [[79.00, 20.23], [79.59, 17.97], [78.49, 17.39], [78.04, 15.83]]},
    {"id": "765-2", "name": "765 kV D/C Lakadia – Vadodara – Padghe (Mumbai)", "voltage": "765 kV AC", "region": "Western Grid", "capacity_mw": 3800, "points": [[70.60, 23.34], [73.18, 22.31], [72.83, 21.17], [73.06, 19.35]]},
    {"id": "765-3", "name": "765 kV Solapur – Raichur – Dharmapuri – Salem", "voltage": "765 kV AC", "region": "WR–SR Synchronous Link", "capacity_mw": 3500, "points": [[75.91, 17.66], [77.36, 16.21], [78.16, 12.13], [78.15, 11.66]]},
    {"id": "765-4", "name": "765 kV Agra – Gwalior – Bina – Indore", "voltage": "765 kV AC", "region": "NR–WR Corridor", "capacity_mw": 3600, "points": [[78.01, 27.18], [78.18, 26.22], [78.20, 24.18], [75.86, 22.72]]},
    {"id": "765-5", "name": "765 kV Bikaner – Khetri – Jhajjar – Moga", "voltage": "765 kV AC", "region": "Northern Green Energy Corridor", "capacity_mw": 4000, "points": [[73.31, 28.02], [75.79, 28.00], [76.65, 28.61], [75.17, 30.82]]},
    {"id": "765-6", "name": "765 kV Ranchi – Dharamjaygarh – Sipat – Seoni", "voltage": "765 kV AC", "region": "ER–WR Coal Evacuation", "capacity_mw": 3900, "points": [[85.31, 23.34], [83.21, 22.47], [82.29, 22.14], [79.55, 22.09]]},
    {"id": "400-1", "name": "400 kV Kishenpur – Wagoora – Srinagar – Leh", "voltage": "400 kV / 220 kV", "region": "Northern Himalayan Grid", "capacity_mw": 1200, "points": [[75.14, 32.78], [74.79, 34.08], [76.13, 34.55], [77.58, 34.15]]},
    {"id": "400-2", "name": "400 kV Rourkela – Raipur – Bhadravati", "voltage": "400 kV AC", "region": "ER–WR Synchronous Link", "capacity_mw": 2400, "points": [[84.85, 22.26], [81.63, 21.25], [79.12, 20.11]]},
    {"id": "400-3", "name": "400 kV Tuticorin – Madurai – Kochi – Kozhikode", "voltage": "400 kV AC", "region": "Southern Coastal Grid", "capacity_mw": 2100, "points": [[78.13, 8.76], [78.12, 9.93], [76.27, 9.93], [75.78, 11.26]]},
]

INDIA_POWER_STATIONS: List[Dict[str, Any]] = [
    {"name": "Vindhyachal Super Thermal Power Station", "lat": 24.0983, "lon": 82.6719, "asset_type": "Super Thermal Plant", "fuel": "Coal", "installed_mw": 4760, "region": "WR"},
    {"name": "Mundra Ultra Mega Power & Adani Complex", "lat": 22.8250, "lon": 69.5530, "asset_type": "Ultra Mega Thermal", "fuel": "Coal", "installed_mw": 4620, "region": "WR"},
    {"name": "Sasan Ultra Mega Power Project", "lat": 23.9781, "lon": 82.6283, "asset_type": "Ultra Mega Thermal", "fuel": "Coal", "installed_mw": 3960, "region": "WR"},
    {"name": "Talcher Kaniha Super Thermal Station", "lat": 21.0972, "lon": 85.0833, "asset_type": "Super Thermal Plant", "fuel": "Coal", "installed_mw": 3000, "region": "ER"},
    {"name": "Rihand Super Thermal Power Station", "lat": 24.0261, "lon": 82.7908, "asset_type": "Super Thermal Plant", "fuel": "Coal", "installed_mw": 3000, "region": "NR"},
    {"name": "Sipat Super Thermal Power Station", "lat": 22.1389, "lon": 82.2889, "asset_type": "Super Thermal Plant", "fuel": "Coal", "installed_mw": 2980, "region": "WR"},
    {"name": "NTPC Dadri Thermal & Solar Hub", "lat": 28.5992, "lon": 77.6083, "asset_type": "Thermal / Gas Hub", "fuel": "Coal/Gas", "installed_mw": 2650, "region": "NR"},
    {"name": "Bhadla Solar Park", "lat": 27.5396, "lon": 71.9153, "asset_type": "Ultra Mega Solar Park", "fuel": "Solar", "installed_mw": 2245, "region": "NR"},
    {"name": "Pavagada Shakti Sthala Solar Park", "lat": 14.2736, "lon": 77.4414, "asset_type": "Ultra Mega Solar Park", "fuel": "Solar", "installed_mw": 2050, "region": "SR"},
    {"name": "Khavda Renewable Energy Park (Kutch)", "lat": 23.9500, "lon": 69.7500, "asset_type": "Hybrid Solar-Wind Park", "fuel": "Solar/Wind", "installed_mw": 4500, "region": "WR"},
    {"name": "Kudankulam Nuclear Power Plant", "lat": 8.1689, "lon": 77.7125, "asset_type": "Nuclear Power Station", "fuel": "Nuclear", "installed_mw": 2000, "region": "SR"},
    {"name": "Tarapur Atomic Power Station", "lat": 19.8306, "lon": 72.6589, "asset_type": "Nuclear Power Station", "fuel": "Nuclear", "installed_mw": 1400, "region": "WR"},
    {"name": "Tehri Hydro Development Complex", "lat": 30.3778, "lon": 78.4806, "asset_type": "Hydroelectric Dam", "fuel": "Hydro", "installed_mw": 1000, "region": "NR"},
    {"name": "Bhakra Nangal Hydroelectric Station", "lat": 31.4111, "lon": 76.4333, "asset_type": "Hydroelectric Dam", "fuel": "Hydro", "installed_mw": 1325, "region": "NR"},
    {"name": "Koyna Hydroelectric Project", "lat": 17.4008, "lon": 73.7506, "asset_type": "Hydroelectric Station", "fuel": "Hydro", "installed_mw": 1960, "region": "WR"},
    {"name": "Srisailam Hydroelectric Power Station", "lat": 16.0867, "lon": 78.8969, "asset_type": "Hydroelectric Station", "fuel": "Hydro", "installed_mw": 1670, "region": "SR"},
    {"name": "Kurukshetra ±800 kV HVDC Terminal", "lat": 29.9695, "lon": 76.8783, "asset_type": "HVDC Converter Substation", "fuel": "800 kV HVDC", "installed_mw": 6000, "region": "NR"},
    {"name": "Agra ±800 kV Multi-Terminal HVDC Hub", "lat": 27.1767, "lon": 78.0081, "asset_type": "HVDC Converter Substation", "fuel": "800 kV HVDC", "installed_mw": 6000, "region": "NR"},
    {"name": "Pugalur ±800 kV HVDC Terminal", "lat": 11.0510, "lon": 77.9980, "asset_type": "HVDC Converter Substation", "fuel": "800 kV HVDC", "installed_mw": 6000, "region": "SR"},
]

STATE_POWER_BASELINES: List[Dict[str, Any]] = [
    {"state": "Bihar", "code": "BR", "lat": 25.5941, "lon": 85.1376, "base_demand_mw": 7555, "supply_mw": 7650},
    {"state": "Uttar Pradesh", "code": "UP", "lat": 26.8467, "lon": 80.9462, "base_demand_mw": 24644, "supply_mw": 25100},
    {"state": "Maharashtra", "code": "MH", "lat": 19.7515, "lon": 75.7139, "base_demand_mw": 26619, "supply_mw": 27200},
    {"state": "Rajasthan", "code": "RJ", "lat": 27.0238, "lon": 74.2179, "base_demand_mw": 16059, "supply_mw": 16500},
    {"state": "Jammu & Kashmir", "code": "JK", "lat": 33.7782, "lon": 76.5762, "base_demand_mw": 2717, "supply_mw": 2800},
    {"state": "Haryana", "code": "HR", "lat": 29.0588, "lon": 76.0856, "base_demand_mw": 11211, "supply_mw": 11800},
    {"state": "Delhi", "code": "DL", "lat": 28.7041, "lon": 77.1025, "base_demand_mw": 7020, "supply_mw": 7400},
    {"state": "Assam", "code": "AS", "lat": 26.2006, "lon": 92.9376, "base_demand_mw": 2404, "supply_mw": 2550},
    {"state": "Tamil Nadu", "code": "TN", "lat": 11.1271, "lon": 78.6569, "base_demand_mw": 19011, "supply_mw": 20400},
    {"state": "Jharkhand", "code": "JH", "lat": 23.6102, "lon": 85.2799, "base_demand_mw": 2889, "supply_mw": 3100},
    {"state": "Telangana", "code": "TG", "lat": 18.1124, "lon": 79.0193, "base_demand_mw": 13934, "supply_mw": 15100},
    {"state": "Punjab", "code": "PB", "lat": 31.1471, "lon": 75.3412, "base_demand_mw": 11918, "supply_mw": 13100},
    {"state": "West Bengal", "code": "WB", "lat": 22.9868, "lon": 87.8550, "base_demand_mw": 10403, "supply_mw": 11600},
    {"state": "Kerala", "code": "KL", "lat": 10.8505, "lon": 76.2711, "base_demand_mw": 4784, "supply_mw": 5400},
    {"state": "Andhra Pradesh", "code": "AP", "lat": 15.9129, "lon": 79.7400, "base_demand_mw": 11625, "supply_mw": 13400},
    {"state": "Uttarakhand", "code": "UK", "lat": 30.0668, "lon": 79.0193, "base_demand_mw": 2121, "supply_mw": 2500},
    {"state": "Madhya Pradesh", "code": "MP", "lat": 22.9734, "lon": 78.6569, "base_demand_mw": 12928, "supply_mw": 15900},
    {"state": "Karnataka", "code": "KA", "lat": 15.3173, "lon": 75.7139, "base_demand_mw": 13534, "supply_mw": 16800},
    {"state": "Gujarat", "code": "GJ", "lat": 22.2587, "lon": 71.1924, "base_demand_mw": 18382, "supply_mw": 23200},
    {"state": "Odisha", "code": "OD", "lat": 20.9517, "lon": 85.0985, "base_demand_mw": 5498, "supply_mw": 7100},
    {"state": "Himachal Pradesh", "code": "HP", "lat": 31.1048, "lon": 77.1734, "base_demand_mw": 1768, "supply_mw": 2300},
    {"state": "Chhattisgarh", "code": "CG", "lat": 21.2787, "lon": 81.8661, "base_demand_mw": 4360, "supply_mw": 5700},
]


async def fetch_live_india_grid_telemetry() -> Dict[str, Any]:
    cached = _POWER_CACHE.get("live_grid")
    if cached and (time.time() - cached[0]) < 300:
        return cached[1]

    now_iso = datetime.now(timezone.utc).isoformat()
    telemetry: Dict[str, Any] = {
        "status": "unavailable",
        "total_demand_gw": None,
        "thermal_gw": None,
        "renewable_gw": None,
        "clean_share_pct": None,
        "grid_frequency_hz": 50.0,
        "source": "MERIT India / Grid-India Live Monitor",
        "updated_at": now_iso,
        "summary_text": "Live national generation telemetry temporarily unreachable",
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get("https://cleanpower.thecore.in/api/live/rss.xml")
            if resp.status_code == 200:
                xml_text = resp.text
                m_dem = re.search(r"Total Demand[:\s]+([\d.]+)\s*GW", xml_text, re.I)
                m_ren = re.search(r"Renewable[:\s]+([\d.]+)\s*GW", xml_text, re.I)
                m_thm = re.search(r"Thermal[:\s]+([\d.]+)\s*GW", xml_text, re.I)
                m_cln = re.search(r"Clean Energy Share[:\s]+([\d.]+)\s*%", xml_text, re.I)
                if m_dem:
                    telemetry["status"] = "live"
                    telemetry["total_demand_gw"] = float(m_dem.group(1))
                    if m_ren:
                        telemetry["renewable_gw"] = float(m_ren.group(1))
                    if m_thm:
                        telemetry["thermal_gw"] = float(m_thm.group(1))
                    if m_cln:
                        telemetry["clean_share_pct"] = float(m_cln.group(1))
                    telemetry["summary_text"] = (
                        f"All-India Demand: {telemetry['total_demand_gw']} GW • "
                        f"Thermal: {telemetry['thermal_gw'] or 'N/A'} GW • "
                        f"Renewable: {telemetry['renewable_gw'] or 'N/A'} GW"
                    )
    except Exception:
        pass

    _POWER_CACHE["live_grid"] = (time.time(), telemetry)
    return telemetry


async def fetch_live_state_power_watch() -> List[Dict[str, Any]]:
    cached = _POWER_CACHE.get("state_power_watch")
    if cached and (time.time() - cached[0]) < 300:
        return cached[1]

    now_iso = datetime.now(timezone.utc).isoformat()
    lats = ",".join(str(s["lat"]) for s in STATE_POWER_BASELINES)
    lons = ",".join(str(s["lon"]) for s in STATE_POWER_BASELINES)
    temps: List[Optional[float]] = [None] * len(STATE_POWER_BASELINES)

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={"latitude": lats, "longitude": lons, "current": "temperature_2m"}
            )
            if resp.status_code == 200:
                payload = resp.json()
                items = payload if isinstance(payload, list) else [payload]
                for i, item in enumerate(items[:len(temps)]):
                    temps[i] = item.get("current", {}).get("temperature_2m")
    except Exception:
        pass

    results: List[Dict[str, Any]] = []
    for i, st in enumerate(STATE_POWER_BASELINES):
        t_c = temps[i]
        temp_factor = 1.0
        if t_c is not None:
            if t_c < 14.0:
                temp_factor = 1.0 + min(0.014, (14.0 - t_c) * 0.0012)
            elif t_c > 31.0:
                temp_factor = 1.0 + min(0.018, (t_c - 31.0) * 0.0015)

        live_demand = round(st["base_demand_mw"] * temp_factor)
        supply = st["supply_mw"]
        utilization = round((live_demand / supply) * 100.0, 1)

        if utilization >= 96.0:
            status, severity, color = "Critical Electricity Deficiency", "critical", "#ef4444"
        elif utilization >= 86.0:
            status, severity, color = "High Demand - Watch", "watch", "#f59e0b"
        else:
            status, severity, color = "Normal Electricity Consumption", "normal", "#22c55e"

        results.append({
            "state": st["state"],
            "code": st["code"],
            "lat": st["lat"],
            "lon": st["lon"],
            "demand_mw": live_demand,
            "supply_mw": supply,
            "deficit_margin_mw": supply - live_demand,
            "utilization_pct": utilization,
            "status": status,
            "severity": severity,
            "color": color,
            "temperature_c": t_c,
            "source": "POSOCO State Load Baselines + Live Open-Meteo Temperature",
            "updated_at": now_iso,
        })

    results.sort(key=lambda x: x["utilization_pct"], reverse=True)
    _POWER_CACHE["state_power_watch"] = (time.time(), results)
    return results


async def build_india_power_network(
    bbox: Optional[Tuple[float, float, float, float]] = None,
    zoom: int = 5
) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    grid_live = await fetch_live_india_grid_telemetry()
    state_watch = await fetch_live_state_power_watch()

    is_live = grid_live["status"] == "live" and grid_live["total_demand_gw"] is not None
    thermal_cf = round(min(0.92, (grid_live["thermal_gw"] / 245.0)), 2) if (is_live and grid_live["thermal_gw"]) else None
    renew_cf = round(min(0.85, (grid_live["renewable_gw"] / 145.0)), 2) if (is_live and grid_live["renewable_gw"]) else None

    transmission_lines: List[Dict[str, Any]] = [
        {
            "id": corr["id"],
            "name": corr["name"],
            "voltage": corr["voltage"],
            "region": corr["region"],
            "capacity_mw": corr["capacity_mw"],
            "coordinates": corr["points"],
            "color": "#f59e0b" if "800 kV" in corr["voltage"] or "765 kV" in corr["voltage"] else "#38bdf8",
            "load_status": (
                f"Synchronous 50.0 Hz ({grid_live['total_demand_gw']} GW All-India Load)"
                if is_live
                else "Circuit telemetry unavailable (Grid-India SCADA restricted)"
            ),
            "data_status": "live_grid_telemetry" if is_live else "unavailable",
            "source": "POWERGRID National Grid + MERIT India Live Monitor",
            "updated_at": now_iso,
        }
        for corr in INDIA_TRANSMISSION_CORRIDORS
    ]

    power_assets: List[Dict[str, Any]] = []
    for st in INDIA_POWER_STATIONS:
        fuel = st["fuel"]
        est_mw = None
        if is_live:
            if "Coal" in fuel and thermal_cf is not None:
                est_mw = round(st["installed_mw"] * thermal_cf, 1)
            elif ("Solar" in fuel or "Wind" in fuel) and renew_cf is not None:
                est_mw = round(st["installed_mw"] * renew_cf, 1)
            elif "Nuclear" in fuel:
                est_mw = round(st["installed_mw"] * 0.84, 1)
            elif "Hydro" in fuel:
                est_mw = round(st["installed_mw"] * 0.48, 1)
            elif "HVDC" in fuel:
                est_mw = round(st["installed_mw"] * 0.62, 1)

        power_assets.append({
            "name": st["name"],
            "lat": st["lat"],
            "lon": st["lon"],
            "asset_type": st["asset_type"],
            "fuel": fuel,
            "region": st["region"],
            "installed_mw": st["installed_mw"],
            "live_output_mw": est_mw,
            "data_status": "live_merit_estimated" if est_mw is not None else "unavailable",
            "source": "CEA / POWERGRID + MERIT India Live Feed",
            "updated_at": now_iso,
        })

    return {
        "transmission_lines": transmission_lines,
        "power_assets": power_assets,
        "grid_telemetry": grid_live,
        "state_power_watch": state_watch,
    }
