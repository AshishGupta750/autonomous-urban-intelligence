import csv
import io
from typing import Any, Dict, Optional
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


class IndiaEmergencyDispatchRequest(BaseModel):
    incident_type: str = Field("traffic_accident")
    severity: int = Field(4, ge=1, le=5)
    latitude: float
    longitude: float
    location_name: Optional[str] = None


@router.get("/search")
async def search_india(
    q: str = Query("", description="State, city, district, town, locality, highway, road, or PIN code in India"),
    limit: int = Query(8, ge=1, le=15),
) -> Dict[str, Any]:
    matches = await india_geo_service.search_india_locations(query=q, limit=limit)
    return {"query": q, "count": len(matches), "results": matches}


@router.get("/analyze")
async def analyze_india_region(
    lat: float = Query(28.6139, ge=6.0, le=37.5, description="Latitude inside India"),
    lon: float = Query(77.2090, ge=68.0, le=97.5, description="Longitude inside India"),
    scenario_stress: str = Query("normal", description="normal | monsoon_surge | heatwave_peak"),
) -> Dict[str, Any]:
    if scenario_stress not in {"normal", "monsoon_surge", "heatwave_peak"}:
        raise HTTPException(status_code=400, detail="Invalid scenario_stress")
    res = await india_engine.analyze_india_location(lat=lat, lon=lon, scenario_stress=scenario_stress)
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@router.get("/report.csv")
async def export_india_report_csv(
    lat: float = Query(28.6139, ge=6.0, le=37.5),
    lon: float = Query(77.2090, ge=68.0, le=97.5),
    domain: str = Query("all", description="all | traffic | electricity | water | environment | emergency"),
) -> StreamingResponse:
    data = await india_engine.analyze_india_location(lat=lat, lon=lon, scenario_stress="normal")
    if "error" in data:
        raise HTTPException(status_code=400, detail=data["error"])

    buf = io.StringIO()
    writer = csv.writer(buf)
    loc = data["location"]
    tel = data["telemetry"]
    ov = data["overview"]

    writer.writerow(["Autonomous Urban Intelligence — India Infrastructure Report"])
    writer.writerow(["Region", loc.get("name"), "State", loc.get("state"), "Generated At (UTC)", tel.get("observed_at")])
    writer.writerow([])
    writer.writerow(["Category", "Metric", "Value", "Provenance / Source"])
    writer.writerow(["Traffic", "Mean Corridor Congestion (%)", ov.get("traffic_congestion_pct"), "OpenStreetMap Road Network + Flow Model"])
    writer.writerow(["Electricity", "State Power Demand (MW)", ov.get("state_demand_mw"), data["power_grid"]["data_origin"]])
    writer.writerow(["Electricity", "National Grid Demand (GW)", ov.get("power_demand_gw"), data["power_grid"]["data_origin"]])
    writer.writerow(["Water & Flood", "3-Hour Rainfall Forecast (mm)", ov.get("rainfall_3h_mm"), tel.get("weather_origin")])
    writer.writerow(["Water & Flood", "GloFAS River Discharge (m3/s)", tel.get("river_discharge_m3s"), tel.get("hydro_origin")])
    writer.writerow(["Environment", "Air Quality Index (AQI)", ov.get("aqi_index"), tel.get("aq_origin")])
    writer.writerow(["Environment", "PM2.5 / PM10 (ug/m3)", f"{tel.get('pm25')} / {tel.get('pm10')}", tel.get("aq_origin")])
    writer.writerow([])
    writer.writerow(["AI Detected Problem", "Severity", "Confidence (%)", "Recommended Solution"])
    for p in data.get("problems_and_solutions", []):
        writer.writerow([p["problem"], p["severity"], p["confidence_pct"], p["recommended_solution"]])

    buf.seek(0)
    filename = f"AUI_India_{loc.get('short_name', 'Region').replace(' ', '_')}_{domain}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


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
    infra = await india_geo_service.get_local_roads_and_facilities(
        lat=payload.latitude,
        lon=payload.longitude,
        radius_m=5000,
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
