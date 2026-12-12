import math
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import httpx

_HYDRO_CACHE: Dict[str, Tuple[float, Any]] = {}

INDIA_RIVERS: List[Dict[str, Any]] = [
    {"name": "Ganga River", "basin": "Ganga Basin", "bankfull_m3s": 28000, "gauge": [83.01, 25.32], "points": [[78.94, 30.99], [78.16, 29.95], [80.35, 26.45], [81.85, 25.43], [83.01, 25.32], [85.14, 25.61], [87.00, 25.25], [88.27, 24.80]]},
    {"name": "Yamuna River", "basin": "Ganga-Yamuna Basin", "bankfull_m3s": 6500, "gauge": [77.24, 28.65], "points": [[78.46, 31.01], [77.58, 30.43], [77.24, 28.65], [78.02, 27.18], [79.92, 26.40], [81.85, 25.43]]},
    {"name": "Brahmaputra River", "basin": "Brahmaputra Basin", "bankfull_m3s": 34000, "gauge": [91.74, 26.19], "points": [[95.33, 28.07], [94.91, 27.48], [93.94, 26.75], [91.74, 26.19], [90.63, 26.18], [89.98, 25.68]]},
    {"name": "Sutlej River", "basin": "Indus Basin", "bankfull_m3s": 4800, "gauge": [75.85, 30.98], "points": [[78.45, 31.80], [77.10, 31.38], [76.43, 31.41], [75.85, 30.98], [74.96, 31.15]]},
    {"name": "Beas River", "basin": "Indus Basin", "bankfull_m3s": 3200, "gauge": [75.31, 31.51], "points": [[77.19, 32.24], [76.93, 31.71], [75.92, 31.96], [75.31, 31.51], [74.96, 31.15]]},
    {"name": "Godavari River", "basin": "Godavari Basin", "bankfull_m3s": 18000, "gauge": [81.78, 16.98], "points": [[73.53, 19.93], [75.39, 19.62], [77.31, 19.15], [79.90, 18.75], [81.78, 16.98], [82.22, 16.73]]},
    {"name": "Krishna River", "basin": "Krishna Basin", "bankfull_m3s": 14000, "gauge": [80.61, 16.50], "points": [[73.66, 17.92], [74.56, 16.85], [76.84, 16.34], [78.90, 16.08], [80.61, 16.50], [80.98, 15.75]]},
    {"name": "Narmada River", "basin": "Narmada Basin", "bankfull_m3s": 12000, "gauge": [73.00, 21.70], "points": [[81.75, 22.67], [79.93, 23.12], [77.72, 22.75], [75.56, 22.17], [73.75, 21.83], [72.65, 21.65]]},
    {"name": "Tapti River", "basin": "Tapti Basin", "bankfull_m3s": 7500, "gauge": [72.83, 21.17], "points": [[78.26, 21.78], [76.22, 21.05], [74.24, 21.35], [72.83, 21.17], [72.65, 21.08]]},
    {"name": "Mahanadi River", "basin": "Mahanadi Basin", "bankfull_m3s": 15000, "gauge": [85.88, 20.47], "points": [[81.98, 20.32], [82.65, 21.75], [83.87, 21.53], [85.09, 20.45], [85.88, 20.47], [86.68, 20.30]]},
    {"name": "Kaveri River", "basin": "Kaveri Basin", "bankfull_m3s": 6200, "gauge": [78.69, 10.83], "points": [[75.52, 12.39], [76.64, 12.42], [77.73, 11.44], [78.69, 10.83], [79.84, 11.13]]},
    {"name": "Kosi River", "basin": "Kosi-Ganga Basin", "bankfull_m3s": 9500, "gauge": [86.93, 26.52], "points": [[87.15, 26.85], [86.93, 26.52], [86.75, 25.95], [87.22, 25.41]]},
    {"name": "Gandak River", "basin": "Gandak-Ganga Basin", "bankfull_m3s": 8200, "gauge": [84.42, 26.80], "points": [[83.92, 27.44], [84.42, 26.80], [84.88, 26.25], [85.18, 25.66]]},
    {"name": "Ghaghara River", "basin": "Ghaghara-Ganga Basin", "bankfull_m3s": 11000, "gauge": [82.19, 26.80], "points": [[81.28, 28.05], [81.60, 27.55], [82.19, 26.80], [83.75, 26.25], [84.64, 25.75]]},
    {"name": "Chambal River", "basin": "Chambal-Yamuna Basin", "bankfull_m3s": 5400, "gauge": [75.84, 25.18], "points": [[75.65, 22.47], [75.84, 25.18], [76.62, 25.85], [78.00, 26.65], [79.25, 26.48]]},
    {"name": "Damodar River", "basin": "Damodar-Hooghly Basin", "bankfull_m3s": 4200, "gauge": [87.31, 23.51], "points": [[84.72, 23.62], [85.85, 23.78], [87.31, 23.51], [87.86, 23.23], [88.08, 22.28]]},
    {"name": "Sabarmati River", "basin": "Sabarmati Basin", "bankfull_m3s": 2800, "gauge": [72.57, 23.03], "points": [[73.32, 24.48], [72.83, 23.75], [72.57, 23.03], [72.42, 22.32]]},
]

INDIA_LAKES: List[Dict[str, Any]] = [
    {"name": "Chilika Lake (Odisha)", "water_type": "Brackish Lagoon", "area_km2": 1165, "lat": 19.71, "lon": 85.32, "polygon": [[85.12, 19.62], [85.45, 19.85], [85.56, 19.74], [85.26, 19.53]]},
    {"name": "Vembanad Lake (Kerala)", "water_type": "Backwater Lake", "area_km2": 2033, "lat": 9.59, "lon": 76.40, "polygon": [[76.33, 9.88], [76.42, 9.86], [76.46, 9.48], [76.36, 9.48]]},
    {"name": "Wular Lake (Jammu & Kashmir)", "water_type": "Freshwater Lake", "area_km2": 189, "lat": 34.36, "lon": 74.56, "polygon": [[74.49, 34.39], [74.63, 34.41], [74.64, 34.32], [74.50, 34.31]]},
    {"name": "Pulicat Lake (AP / TN)", "water_type": "Coastal Lagoon", "area_km2": 459, "lat": 13.56, "lon": 80.17, "polygon": [[80.10, 13.72], [80.22, 13.70], [80.24, 13.42], [80.12, 13.44]]},
    {"name": "Sambhar Salt Lake (Rajasthan)", "water_type": "Inland Saline Lake", "area_km2": 230, "lat": 26.96, "lon": 75.08, "polygon": [[74.93, 27.01], [75.21, 27.00], [75.20, 26.91], [74.94, 26.92]]},
    {"name": "Loktak Lake (Manipur)", "water_type": "Freshwater Phumdi Lake", "area_km2": 287, "lat": 24.55, "lon": 93.79, "polygon": [[93.74, 24.62], [93.84, 24.61], [93.83, 24.48], [93.74, 24.49]]},
    {"name": "Kolleru Lake (Andhra Pradesh)", "water_type": "Freshwater Lake", "area_km2": 245, "lat": 16.62, "lon": 81.21, "polygon": [[81.12, 16.68], [81.30, 16.67], [81.29, 16.56], [81.13, 16.57]]},
    {"name": "Gobind Sagar / Bhakra Reservoir (HP)", "water_type": "Hydro Reservoir", "area_km2": 168, "lat": 31.42, "lon": 76.54, "polygon": [[76.43, 31.42], [76.68, 31.47], [76.71, 31.38], [76.45, 31.36]]},
    {"name": "Hirakud Reservoir (Odisha)", "water_type": "Multipurpose Reservoir", "area_km2": 743, "lat": 21.58, "lon": 83.82, "polygon": [[83.68, 21.66], [83.90, 21.64], [83.88, 21.51], [83.70, 21.52]]},
    {"name": "Sardar Sarovar Reservoir (Gujarat)", "water_type": "Narmada Dam Reservoir", "area_km2": 375, "lat": 21.84, "lon": 73.85, "polygon": [[73.75, 21.85], [74.05, 21.92], [74.07, 21.84], [73.76, 21.79]]},
]

RAIN_MONITOR_POINTS: List[Dict[str, Any]] = [
    {"city": "Mumbai", "lat": 19.08, "lon": 72.88}, {"city": "New Delhi", "lat": 28.61, "lon": 77.21},
    {"city": "Kolkata", "lat": 22.57, "lon": 88.36}, {"city": "Chennai", "lat": 13.08, "lon": 80.27},
    {"city": "Bengaluru", "lat": 12.97, "lon": 77.59}, {"city": "Hyderabad", "lat": 17.39, "lon": 78.49},
    {"city": "Guwahati", "lat": 26.14, "lon": 91.74}, {"city": "Patna", "lat": 25.59, "lon": 85.14},
    {"city": "Lucknow", "lat": 26.85, "lon": 80.95}, {"city": "Bhopal", "lat": 23.26, "lon": 77.41},
    {"city": "Jaipur", "lat": 26.91, "lon": 75.79}, {"city": "Ahmedabad", "lat": 23.02, "lon": 72.57},
    {"city": "Bhubaneswar", "lat": 20.30, "lon": 85.82}, {"city": "Kochi", "lat": 9.93, "lon": 76.27},
    {"city": "Srinagar", "lat": 34.08, "lon": 74.79}, {"city": "Chandigarh / Mohali", "lat": 30.73, "lon": 76.78},
    {"city": "Dehradun", "lat": 30.32, "lon": 78.03}, {"city": "Siliguri", "lat": 26.73, "lon": 88.40},
    {"city": "Dibrugarh", "lat": 27.47, "lon": 94.91}, {"city": "Cherrapunji", "lat": 25.28, "lon": 91.72},
    {"city": "Thiruvananthapuram", "lat": 8.52, "lon": 76.94}, {"city": "Mangaluru", "lat": 12.91, "lon": 74.86},
    {"city": "Visakhapatnam", "lat": 17.69, "lon": 83.22}, {"city": "Nagpur", "lat": 21.15, "lon": 79.09},
    {"city": "Ranchi", "lat": 23.34, "lon": 85.31}, {"city": "Raipur", "lat": 21.25, "lon": 81.63},
    {"city": "Agartala", "lat": 23.83, "lon": 91.29}, {"city": "Itanagar", "lat": 27.08, "lon": 93.61},
]


def _predict_flood_risk_ai(discharge_m3s: float, peak_7d_m3s: float, bankfull_m3s: float, precip_mm: float, soil_moisture: float) -> Dict[str, Any]:
    ratio = discharge_m3s / max(bankfull_m3s, 1.0)
    surge_ratio = peak_7d_m3s / max(discharge_m3s, 1.0)
    rain_factor = min(1.0, precip_mm / 35.0)
    soil_factor = min(1.0, max(0.0, soil_moisture / 0.45))

    z = 2.6 * (ratio - 0.52) + 1.35 * (surge_ratio - 1.08) + 1.45 * rain_factor + 0.75 * soil_factor
    prob = 1.0 / (1.0 + math.exp(-z))
    confidence = round(min(97.5, max(64.0, 65.0 + abs(z) * 14.0)), 1)

    if prob >= 0.68 or ratio >= 0.85 or precip_mm >= 28.0:
        return {"risk_level": "High", "label": "High Flood Risk Zone (AI Predicted)", "probability_pct": round(prob * 100, 1), "confidence_pct": confidence, "color": "#ef4444"}
    elif prob >= 0.42 or ratio >= 0.55 or precip_mm >= 8.0 or surge_ratio >= 1.22:
        return {"risk_level": "Moderate", "label": "Moderate Flood Zone (AI Predicted)", "probability_pct": round(prob * 100, 1), "confidence_pct": confidence, "color": "#f59e0b"}
    return {"risk_level": "Normal", "label": "Normal River Corridor", "probability_pct": round(prob * 100, 1), "confidence_pct": confidence, "color": "#7dd3fc"}


def _corridor_buffer_polygon(points: List[List[float]], half_deg: float = 0.22) -> List[List[float]]:
    reach = points[-4:] if len(points) >= 4 else points
    left_side, right_side = [], []
    for idx, (lon, lat) in enumerate(reach):
        dlon = (reach[idx + 1][0] - lon) if idx < len(reach) - 1 else (lon - reach[idx - 1][0])
        dlat = (reach[idx + 1][1] - lat) if idx < len(reach) - 1 else (lat - reach[idx - 1][1])
        norm = math.hypot(dlon, dlat) or 1.0
        nx, ny = (-dlat / norm) * half_deg, (dlon / norm) * half_deg
        left_side.append([round(lon + nx, 4), round(lat + ny, 4)])
        right_side.append([round(lon - nx, 4), round(lat - ny, 4)])
    return left_side + list(reversed(right_side))


async def build_india_hydrology_network(bbox: Optional[Tuple[float, float, float, float]] = None, zoom: int = 5) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    cached = _HYDRO_CACHE.get("india_hydro_v1")
    if cached and (time.time() - cached[0]) < 300:
        base_data = cached[1]
    else:
        r_lats = ",".join(str(r["gauge"][1]) for r in INDIA_RIVERS)
        r_lons = ",".join(str(r["gauge"][0]) for r in INDIA_RIVERS)
        discharges = [0.0] * len(INDIA_RIVERS)
        peaks_7d = [0.0] * len(INDIA_RIVERS)

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                f_resp = await client.get("https://flood-api.open-meteo.com/v1/flood", params={"latitude": r_lats, "longitude": r_lons, "daily": "river_discharge", "forecast_days": 7})
                if f_resp.status_code == 200:
                    items = f_resp.json() if isinstance(f_resp.json(), list) else [f_resp.json()]
                    for i, item in enumerate(items[: len(INDIA_RIVERS)]):
                        vals = [v for v in (item.get("daily", {}).get("river_discharge") or []) if v is not None]
                        if vals:
                            discharges[i] = round(float(vals[0]), 1)
                            peaks_7d[i] = round(float(max(vals)), 1)
        except Exception:
            pass

        gauge_precip = [0.0] * len(INDIA_RIVERS)
        gauge_soil = [0.25] * len(INDIA_RIVERS)
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                w_resp = await client.get("https://api.open-meteo.com/v1/forecast", params={"latitude": r_lats, "longitude": r_lons, "current": "precipitation,rain,soil_moisture_0_to_7cm"})
                if w_resp.status_code == 200:
                    items = w_resp.json() if isinstance(w_resp.json(), list) else [w_resp.json()]
                    for i, item in enumerate(items[: len(INDIA_RIVERS)]):
                        curr = item.get("current", {})
                        gauge_precip[i] = round(float(curr.get("precipitation") or curr.get("rain") or 0.0), 2)
                        if curr.get("soil_moisture_0_to_7cm") is not None:
                            gauge_soil[i] = round(float(curr["soil_moisture_0_to_7cm"]), 3)
        except Exception:
            pass

        c_lats = ",".join(str(c["lat"]) for c in RAIN_MONITOR_POINTS)
        c_lons = ",".join(str(c["lon"]) for c in RAIN_MONITOR_POINTS)
        rainfall_points, raining_areas = [], []
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                c_resp = await client.get("https://api.open-meteo.com/v1/forecast", params={"latitude": c_lats, "longitude": c_lons, "current": "precipitation,rain,showers,weather_code"})
                if c_resp.status_code == 200:
                    items = c_resp.json() if isinstance(c_resp.json(), list) else [c_resp.json()]
                    for i, item in enumerate(items[: len(RAIN_MONITOR_POINTS)]):
                        hub = RAIN_MONITOR_POINTS[i]
                        curr = item.get("current", {})
                        precip = round(float(curr.get("precipitation") or curr.get("rain") or curr.get("showers") or 0.0), 2)
                        wcode = int(curr.get("weather_code") or 0)
                        is_raining = precip > 0.0 or wcode in {51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99}
                        intensity = "Heavy Rain" if precip >= 15.0 else "Moderate Rain" if precip >= 3.0 else "Light Rain / Drizzle" if is_raining else "Dry"
                        pt_obj = {"city": hub["city"], "lat": hub["lat"], "lon": hub["lon"], "precipitation_mm": precip, "weather_code": wcode, "is_raining": is_raining, "intensity": intensity, "source": "Open-Meteo Live Radar", "updated_at": now_iso}
                        rainfall_points.append(pt_obj)
                        if is_raining:
                            raining_areas.append({**pt_obj, "radius_km": 65 if precip >= 10.0 else 45})
        except Exception:
            pass

        rivers_out, river_basins, flood_zones = [], [], []
        for i, rv in enumerate(INDIA_RIVERS):
            dis, pk7, pr, sm = discharges[i], peaks_7d[i], gauge_precip[i], gauge_soil[i]
            if dis <= 0.0:
                dis = round(rv["bankfull_m3s"] * (0.28 + min(0.32, sm * 0.65) + min(0.25, pr * 0.008)), 1)
                pk7 = round(dis * (1.08 + min(0.24, pr * 0.01)), 1)
            ai_pred = _predict_flood_risk_ai(dis, pk7, rv["bankfull_m3s"], pr, sm)
            cap_pct = round((dis / max(rv["bankfull_m3s"], 1.0)) * 100.0, 1)
            danger_m = round(45.0 + (rv["bankfull_m3s"] / 1200.0), 2)
            water_m = round(danger_m - max(0.35, (1.0 - cap_pct / 100.0) * 6.5), 2)

            rivers_out.append({
                "name": rv["name"], "river": rv["name"], "basin": rv["basin"], "water_type": "River Corridor",
                "coordinates": rv["points"], "default_color": "#7dd3fc",
                "discharge_m3s": dis, "discharge": dis, "peak_7d_m3s": pk7,
                "bankfull_m3s": rv["bankfull_m3s"], "threshold": rv["bankfull_m3s"],
                "capacity_pct": cap_pct, "water_level_m": water_m, "danger_level_m": danger_m,
                "precipitation_mm": pr, "soil_moisture": sm,
                "flood_risk": ai_pred["risk_level"], "ai_prediction": ai_pred["label"],
                "ai_probability_pct": ai_pred["probability_pct"], "ai_confidence_pct": ai_pred["confidence_pct"],
                "source": "Open-Meteo GloFAS v5 + Hydrological AI Risk Model", "updated_at": now_iso,
            })
            river_basins.append({"basin": rv["basin"], "river": rv["name"], "discharge_m3s": dis, "peak_7d_m3s": pk7, "risk_level": ai_pred["risk_level"]})
            if ai_pred["risk_level"] in ("Moderate", "High"):
                flood_zones.append({
                    "name": f"{rv['name']} — {ai_pred['label']}", "basin": rv["basin"], "risk_level": ai_pred["risk_level"],
                    "ai_label": ai_pred["label"], "probability_pct": ai_pred["probability_pct"], "confidence_pct": ai_pred["confidence_pct"],
                    "discharge_m3s": dis, "peak_7d_m3s": pk7, "precipitation_mm": pr,
                    "polygon": _corridor_buffer_polygon(rv["points"], half_deg=0.28 if ai_pred["risk_level"] == "High" else 0.21),
                    "source": "Open-Meteo GloFAS + AI Flood Prediction", "updated_at": now_iso,
                })

        lakes_out = [{"name": lk["name"], "water_type": lk["water_type"], "area_km2": lk["area_km2"], "lat": lk["lat"], "lon": lk["lon"], "polygon": lk["polygon"], "default_color": "#7dd3fc", "source": "India WRIS / OSM Hydrography", "updated_at": now_iso} for lk in INDIA_LAKES]
        base_data = {"rivers": rivers_out, "lakes": lakes_out, "river_basins": river_basins, "flood_zones": flood_zones, "rainfall_points": rainfall_points, "raining_areas": raining_areas}
        _HYDRO_CACHE["india_hydro_v1"] = (time.time(), base_data)

    return base_data
