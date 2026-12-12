from typing import List, Optional
from fastapi import APIRouter, Query
from pydantic import BaseModel
from backend.app.services.spatial_intelligence import (
    analyze_spatial_selection,
    fetch_india_aqi_network,
    fetch_india_emergencies,
    fetch_live_rainfall_and_floods,
    fetch_power_infrastructure,
    fetch_river_networks,
    fetch_road_network,
)

router = APIRouter(prefix="/api/spatial", tags=["spatial"])


class SpatialAnalyzeRequest(BaseModel):
    mode: str = "point"  # "point" | "polygon"
    lat: Optional[float] = None
    lon: Optional[float] = None
    polygon: Optional[List[List[float]]] = None
    zoom: int = 6


@router.get("/india")
async def get_india_spatial_state(
    zoom: int = Query(5, ge=3, le=18),
    south: Optional[float] = None,
    west: Optional[float] = None,
    north: Optional[float] = None,
    east: Optional[float] = None,
):
    bbox = (south, west, north, east) if None not in (south, west, north, east) else None
    roads = await fetch_road_network(bbox=bbox, zoom=zoom)
    rivers = await fetch_river_networks(bbox=bbox)
    hydro = await fetch_live_rainfall_and_floods(rivers)
    power = await fetch_power_infrastructure(bbox=bbox)
    aqi = await fetch_india_aqi_network()
    emergencies = await fetch_india_emergencies()

    return {
        "national_roads": roads,
        "rivers": rivers,
        "rainfall_points": hydro["rainfall_points"],
        "river_basins": hydro["river_basins"],
        "flood_zones": hydro["flood_zones"],
        "transmission_lines": power["transmission_lines"],
        "power_assets": power["power_assets"],
        "aqi_stations": aqi["aqi_stations"],
        "aqi_standard": aqi["standard"],
        "incidents": emergencies["incidents"],
        "regional_cross_border": emergencies["regional_cross_border"],
    }


@router.post("/analyze")
async def analyze_point_or_polygon(req: SpatialAnalyzeRequest):
    bbox = None
    if req.mode == "polygon" and req.polygon and len(req.polygon) >= 3:
        lons = [p[0] for p in req.polygon]
        lats = [p[1] for p in req.polygon]
        bbox = (min(lats) - 0.1, min(lons) - 0.1, max(lats) + 0.1, max(lons) + 0.1)
    elif req.lat is not None and req.lon is not None:
        bbox = (req.lat - 0.5, req.lon - 0.5, req.lat + 0.5, req.lon + 0.5)

    roads = await fetch_road_network(bbox=bbox, zoom=max(req.zoom, 10))
    rivers = await fetch_river_networks(bbox=bbox)
    hydro = await fetch_live_rainfall_and_floods(rivers)
    power = await fetch_power_infrastructure(bbox=bbox)
    aqi = await fetch_india_aqi_network()
    emergencies = await fetch_india_emergencies()

    return analyze_spatial_selection(
        mode=req.mode,
        lat=req.lat,
        lon=req.lon,
        polygon=req.polygon,
        roads=roads,
        aqi_stations=aqi["aqi_stations"],
        rainfall_points=hydro["rainfall_points"],
        river_basins=hydro["river_basins"],
        flood_zones=hydro["flood_zones"],
        power_assets=power["power_assets"],
        incidents=emergencies["incidents"],
    )
