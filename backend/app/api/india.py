import csv
from datetime import datetime, timezone
import io
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.app.services.india_geo_service import india_geo_service
from backend.app.services.india_intelligence_engine import india_engine

router = APIRouter(prefix="/api/v1/india", tags=["India-Wide Digital Twin & Navigation"])


class RouteRequest(BaseModel):
    start_lat: float
    start_lon: float
    end_lat: float
    end_lon: float


class DrawnAreaRequest(BaseModel):
    polygon_coords: List[List[float]] = Field(..., description="List of [lon, lat] vertices")
    scenario_stress: str = "normal"


class IndiaEmergencyDispatchRequest(BaseModel):
    incident_type: str = Field("traffic_accident")
    severity: int = Field(4, ge=1, le=5)
    latitude: float
    longitude: float
    location_name: Optional[str] = None


@router.get("/national-overview")
async def get_national_overview() -> Dict[str, Any]:
    return await india_engine.get_national_overview_layers()


@router.get("/search")
async def search_india(
    q: str = Query("", description="State, city, district, town, locality, highway, road, or PIN code in India"),
    limit: int = Query(8, ge=1, le=15),
) -> Dict[str, Any]:
    matches = await india_geo_service.search_india_locations(query=q, limit=limit)
    return {"query": q, "count": len(matches), "results": matches}


@router.get("/analyze")
async def analyze_india_region(
    lat: float = Query(..., ge=6.0, le=37.5, description="Latitude inside India"),
    lon: float = Query(..., ge=68.0, le=97.5, description="Longitude inside India"),
    scenario_stress: str = Query("normal", description="normal | monsoon_surge | heatwave_peak"),
) -> Dict[str, Any]:
    if scenario_stress not in {"normal", "monsoon_surge", "heatwave_peak"}:
        raise HTTPException(status_code=400, detail="Invalid scenario_stress")
    res = await india_engine.analyze_india_location(lat=lat, lon=lon, scenario_stress=scenario_stress)
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@router.post("/analyze-area")
async def analyze_drawn_area(payload: DrawnAreaRequest) -> Dict[str, Any]:
    if len(payload.polygon_coords) < 3:
        raise HTTPException(status_code=400, detail="Draw at least 3 polygon points on the map.")
    res = await india_engine.analyze_india_location(
        lat=payload.polygon_coords[0][1],
        lon=payload.polygon_coords[0][0],
        scenario_stress=payload.scenario_stress,
        polygon_coords=payload.polygon_coords,
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@router.get("/report.csv")
async def export_india_report_csv(
    lat: float = Query(28.6139, ge=6.0, le=37.5),
    lon: float = Query(77.2090, ge=68.0, le=97.5),
    domain: str = Query("all"),
) -> StreamingResponse:
    data = await india_engine.analyze_india_location(lat=lat, lon=lon, scenario_stress="normal")
    if "error" in data:
        raise HTTPException(status_code=400, detail=data["error"])

    buf = io.StringIO()
    writer = csv.writer(buf)
    loc = data["location"]
    tel = data["telemetry"]
    ov = data["overview"]

    writer.writerow(["Autonomous Urban Intelligence — India Executive Infrastructure Report"])
    writer.writerow(["Target Region", loc.get("name"), "State", loc.get("state"), "Generated At (UTC)", datetime.now(timezone.utc).isoformat()])
    writer.writerow([])
    writer.writerow(["Domain", "Indicator", "Observed / Modeled Value", "Data Source & Provenance"])
    writer.writerow(["Traffic & Mobility", "Mean Corridor Congestion (%)", f"{ov.get('traffic_congestion_pct')}%", "OpenStreetMap Road Network + Diurnal Flow Model"])
    writer.writerow(["Traffic & Mobility", "Mapped Road Segments", data.get("roads_count"), "OpenStreetMap Overpass API"])
    writer.writerow(["Electricity & Grid", "State Power Demand (MW)", f"{ov.get('state_demand_mw')} MW ({ov.get('state_utilization_pct')}% capacity)", data["power_grid"]["data_origin"]])
    writer.writerow(["Water & Flood Risk", "3-Hour Rainfall Forecast (mm)", f"{ov.get('rainfall_3h_mm')} mm", tel.get("weather_origin")])
    writer.writerow(["Water & Flood Risk", "GloFAS River Discharge (m3/s)", f"{tel.get('river_discharge_m3s')} m3/s", tel.get("hydro_origin")])
    writer.writerow(["Water & Flood Risk", "Predicted Flood Risk (%)", f"{ov.get('flood_risk_pct')}%", "Hydrological & Precipitation Model"])
    writer.writerow(["Environment & Air Quality", "National AQI", f"{ov.get('aqi_index')} ({ov.get('aqi_category')})", tel.get("aq_origin")])
    writer.writerow(["Environment & Air Quality", "PM2.5 / PM10 / NO2 / SO2 / O3", f"{tel.get('pm25')} / {tel.get('pm10')} / {tel.get('no2')} / {tel.get('so2')} / {tel.get('o3')} ug/m3", tel.get("aq_origin")])
    writer.writerow(["Meteorology", "Temperature / Humidity / Wind", f"{tel.get('temperature_c')} C / {tel.get('humidity_pct')}% / {tel.get('wind_speed_kmh')} km/h", tel.get("weather_origin")])
    writer.writerow([])
    writer.writerow(["AI Horizon Forecast", "Traffic (%)", "Power Demand (MW)", "AQI", "Flood Risk (%)"])
    for f in data.get("forecast_series", []):
        writer.writerow([f["horizon"], f["traffic_pct"], f["power_mw"], f["aqi"], f["flood_pct"]])
    writer.writerow([])
    writer.writerow(["AI Risk & Problem", "Severity", "Confidence", "Root Cause Analysis", "Human-Approved Action Plan"])
    for p in data.get("problems_and_solutions", []):
        writer.writerow([p["problem"], p["severity"], f"{p['confidence_pct']}%", p["why_detected"], p["recommended_solution"]])

    buf.seek(0)
    filename = f"AUI_India_AI_Report_{loc.get('short_name', 'Region').replace(' ', '_')}_{domain}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/report.md")
async def export_india_ai_brief(
    lat: float = Query(28.6139, ge=6.0, le=37.5),
    lon: float = Query(77.2090, ge=68.0, le=97.5),
) -> Dict[str, Any]:
    data = await india_engine.analyze_india_location(lat=lat, lon=lon, scenario_stress="normal")
    if "error" in data:
        raise HTTPException(status_code=400, detail=data["error"])

    loc = data["location"]
    ov = data["overview"]
    tel = data["telemetry"]
    probs = data.get("problems_and_solutions", [])

    lines = [
        f"# AI Infrastructure Intelligence Assessment — {loc.get('short_name')}, {loc.get('state')}",
        f"**Coordinates:** {loc.get('lat')}°N, {loc.get('lon')}°E | **Observed At:** {tel.get('observed_at')}",
        "",
        "## 1. Executive Multi-Domain Summary",
        f"- **Traffic & Mobility:** Mean congestion is **{ov.get('traffic_congestion_pct')}%** across **{data.get('roads_count')}** mapped OpenStreetMap road corridors.",
        f"- **Electricity & Power Grid:** Regional load stands at **{ov.get('state_demand_mw')} MW** (**{ov.get('state_utilization_pct')}%** of state capacity).",
        f"- **Water & Flood Susceptibility:** Predicted flood risk is **{ov.get('flood_risk_pct')}%** with **{ov.get('rainfall_3h_mm')} mm** 3-hour precipitation and **{tel.get('river_discharge_m3s') or 'N/A'} m³/s** GloFAS river discharge.",
        f"- **Environment & Air Quality:** National AQI is **{ov.get('aqi_index')} ({ov.get('aqi_category')})** — PM2.5: **{tel.get('pm25')} µg/m³**, PM10: **{tel.get('pm10')} µg/m³**, NO₂: **{tel.get('no2')} µg/m³**, O₃: **{tel.get('o3')} µg/m³**.",
        "",
        "## 2. AI-Detected Risks & Recommended Engineering Actions",
    ]
    for idx, p in enumerate(probs, 1):
        lines.extend(
            [
                f"### {idx}. {p['problem']} ({p['severity']} • {p['confidence_pct']}% Confidence)",
                f"- **Root Cause:** {p['why_detected']}",
                f"- **Recommended Intervention:** {p['recommended_solution']}",
                f"- **Evidence Source:** {p['supporting_data']}",
                "",
            ]
        )

    return {"title": f"AI Report — {loc.get('short_name')}", "markdown": "\n".join(lines)}


@router.post("/route")
async def calculate_road_route(payload: RouteRequest) -> Dict[str, Any]:
    return await india_geo_service.compute_osrm_route(
        start_lat=payload.start_lat,
        start_lon=payload.start_lon,
        end_lat=payload.end_lat,
        end_lon=payload.end_lon,
        alternatives=True,
    )


@router.post("/dispatch")
async def dispatch_india_emergency(payload: IndiaEmergencyDispatchRequest) -> Dict[str, Any]:
    infra = await india_geo_service.get_multi_layer_infrastructure(
        lat=payload.latitude,
        lon=payload.longitude,
        radius_m=5500,
    )
    facilities = infra["facilities"]

    preferred = (
        ["fire_station"]
        if payload.incident_type in {"fire", "flood_rescue"}
        else ["hospital", "clinic", "police"]
    )
    matching = [f for f in facilities if f["facility_type"] in preferred] or facilities

    if matching:
        matching.sort(
            key=lambda f: (f["lat"] - payload.latitude) ** 2 + (f["lon"] - payload.longitude) ** 2
        )
        nearest = matching[0]
    else:
        nearest = {
            "id": 0,
            "name": "District Emergency Response Hub",
            "facility_type": "hospital",
            "lat": payload.latitude + 0.012,
            "lon": payload.longitude + 0.012,
            "source": "Regional Dispatch Fallback",
        }

    route_data = await india_geo_service.compute_osrm_route(
        start_lat=nearest["lat"],
        start_lon=nearest["lon"],
        end_lat=payload.latitude,
        end_lon=payload.longitude,
        alternatives=True,
    )
    primary = route_data["routes"][0]

    return {
        "incident_type": payload.incident_type,
        "severity": payload.severity,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "location_name": payload.location_name or f"({payload.latitude:.4f}, {payload.longitude:.4f})",
        "assigned_facility": nearest,
        "road_distance_m": primary["distance_m"],
        "estimated_eta_s": primary["duration_s"] + 45,
        "routes": route_data["routes"],
        "data_origin": "Computed route on Observed OSM road network",
    }
