import hashlib
import logging
import math
import time
from typing import Any, Dict, List, Optional, Tuple
import httpx

logger = logging.getLogger("aui.india_geo")

HEADERS = {
    "User-Agent": "AutonomousUrbanIntelligence-IndiaDigitalTwin/1.0 (academic-research; contact: ashish@aui-india.org)"
}

# Pre-seeded major Indian cities & towns for instant zero-latency search + live Nominatim fallback
INDIA_PRESETS: List[Dict[str, Any]] = [
    {"name": "New Delhi, Delhi", "state": "Delhi", "district": "New Delhi", "lat": 28.6139, "lon": 77.2090, "type": "city"},
    {"name": "Mumbai, Maharashtra", "state": "Maharashtra", "district": "Mumbai Suburban", "lat": 19.0760, "lon": 72.8777, "type": "city"},
    {"name": "Bengaluru, Karnataka", "state": "Karnataka", "district": "Bengaluru Urban", "lat": 12.9716, "lon": 77.5946, "type": "city"},
    {"name": "Dehri-on-Sone, Rohtas, Bihar", "state": "Bihar", "district": "Rohtas", "lat": 24.9076, "lon": 84.1820, "type": "town"},
    {"name": "Chandigarh, UT", "state": "Chandigarh", "district": "Chandigarh", "lat": 30.7333, "lon": 76.7794, "type": "city"},
    {"name": "Chennai, Tamil Nadu", "state": "Tamil Nadu", "district": "Chennai", "lat": 13.0827, "lon": 80.2707, "type": "city"},
    {"name": "Kolkata, West Bengal", "state": "West Bengal", "district": "Kolkata", "lat": 22.5726, "lon": 88.3639, "type": "city"},
    {"name": "Hyderabad, Telangana", "state": "Telangana", "district": "Hyderabad", "lat": 17.3850, "lon": 78.4867, "type": "city"},
    {"name": "Pune, Maharashtra", "state": "Maharashtra", "district": "Pune", "lat": 18.5204, "lon": 73.8567, "type": "city"},
    {"name": "Patna, Bihar", "state": "Bihar", "district": "Patna", "lat": 25.5941, "lon": 85.1376, "type": "city"},
    {"name": "Jaipur, Rajasthan", "state": "Rajasthan", "district": "Jaipur", "lat": 26.9124, "lon": 75.7873, "type": "city"},
    {"name": "Guwahati, Assam", "state": "Assam", "district": "Kamrup Metropolitan", "lat": 26.1445, "lon": 91.7362, "type": "city"},
    {"name": "Mohali, Punjab", "state": "Punjab", "district": "SAS Nagar", "lat": 30.7046, "lon": 76.7179, "type": "city"},
]


class IndiaGeospatialService:
    """
    India-wide geospatial intelligence service using OpenStreetMap Nominatim (geocoding + admin polygons),
    Overpass API (real road geometries, hospitals, fire stations), and OSRM (real road routing).
    """

    def __init__(self) -> None:
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self._ttl = 900.0  # 15-minute cache

    def _get_cached(self, key: str) -> Optional[Any]:
        entry = self._cache.get(key)
        if entry and (time.time() - entry[0]) < self._ttl:
            return entry[1]
        return None

    def _set_cached(self, key: str, val: Any) -> Any:
        self._cache[key] = (time.time(), val)
        return val

    def _build_fallback_polygon(self, lat: float, lon: float, radius_deg: float = 0.045) -> Dict[str, Any]:
        # Octagonal administrative approximation when OSM polygon geometry is absent
        pts = []
        for i in range(9):
            ang = 2.0 * math.pi * (i % 8) / 8.0
            pts.append([round(lon + radius_deg * math.cos(ang), 5), round(lat + radius_deg * 0.85 * math.sin(ang), 5)])
        return {"type": "Polygon", "coordinates": [pts]}

    async def search_india_locations(self, query: str, limit: int = 8) -> List[Dict[str, Any]]:
        q = query.strip()
        if not q:
            return INDIA_PRESETS[:limit]

        cache_key = f"search:{q.lower()}:{limit}"
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        results: List[Dict[str, Any]] = []
        try:
            async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
                resp = await client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": f"{q}, India" if "india" not in q.lower() else q,
                        "countrycodes": "in",
                        "format": "jsonv2",
                        "addressdetails": 1,
                        "polygon_geojson": 1,
                        "limit": limit,
                    },
                )
                if resp.status_code == 200:
                    for item in resp.json():
                        addr = item.get("address", {})
                        results.append(
                            {
                                "place_id": str(item.get("place_id")),
                                "name": item.get("display_name", q),
                                "short_name": item.get("name") or q.split(",")[0],
                                "state": addr.get("state", "India"),
                                "district": addr.get("state_district") or addr.get("county") or addr.get("city", ""),
                                "postcode": addr.get("postcode", ""),
                                "lat": float(item["lat"]),
                                "lon": float(item["lon"]),
                                "type": item.get("type", "place"),
                                "boundingbox": item.get("boundingbox"),
                                "geojson": item.get("geojson"),
                                "source": "OpenStreetMap Nominatim (Observed)",
                            }
                        )
        except Exception as exc:
            logger.warning("Nominatim search fallback triggered for '%s': %s", q, exc)

        if not results:
            q_low = q.lower()
            for p in INDIA_PRESETS:
                if q_low in p["name"].lower() or q_low in p["state"].lower() or q_low in p["district"].lower():
                    results.append(
                        {
                            "place_id": hashlib.md5(p["name"].encode()).hexdigest()[:10],
                            "name": p["name"],
                            "short_name": p["name"].split(",")[0],
                            "state": p["state"],
                            "district": p["district"],
                            "lat": p["lat"],
                            "lon": p["lon"],
                            "type": p["type"],
                            "geojson": self._build_fallback_polygon(p["lat"], p["lon"]),
                            "source": "India Reference Gazetteer",
                        }
                    )

        return self._set_cached(cache_key, results[:limit])

    async def reverse_geocode_india(self, lat: float, lon: float) -> Dict[str, Any]:
        cache_key = f"rev:{round(lat, 3)}:{round(lon, 3)}"
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        try:
            async with httpx.AsyncClient(timeout=7.0, headers=HEADERS) as client:
                resp = await client.get(
                    "https://nominatim.openstreetmap.org/reverse",
                    params={
                        "lat": lat,
                        "lon": lon,
                        "format": "jsonv2",
                        "addressdetails": 1,
                        "polygon_geojson": 1,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    addr = data.get("address", {})
                    if addr.get("country_code", "").lower() not in {"in", ""}:
                        return {"error": "Selected coordinates lie outside India."}
                    out = {
                        "name": data.get("display_name", f"Location ({lat:.4f}, {lon:.4f})"),
                        "short_name": (
                            addr.get("suburb")
                            or addr.get("neighbourhood")
                            or addr.get("city")
                            or addr.get("town")
                            or addr.get("village")
                            or addr.get("county")
                            or "Selected Area"
                        ),
                        "state": addr.get("state", "India"),
                        "district": addr.get("state_district") or addr.get("county", ""),
                        "postcode": addr.get("postcode", ""),
                        "lat": lat,
                        "lon": lon,
                        "geojson": data.get("geojson") or self._build_fallback_polygon(lat, lon, 0.025),
                        "source": "OpenStreetMap Nominatim",
                    }
                    return self._set_cached(cache_key, out)
        except Exception as exc:
            logger.warning("Reverse geocode fallback at (%s, %s): %s", lat, lon, exc)

        return {
            "name": f"Selected Region ({lat:.4f}°N, {lon:.4f}°E), India",
            "short_name": f"Sector ({lat:.3f}, {lon:.3f})",
            "state": "India",
            "district": "Custom Polygon",
            "lat": lat,
            "lon": lon,
            "geojson": self._build_fallback_polygon(lat, lon, 0.025),
            "source": "Local Spatial Coordinates",
        }

    def _traffic_color_for_congestion(self, cong: float) -> Tuple[str, str]:
        if cong < 0.25:
            return "#22c55e", "Normal"
        if cong < 0.48:
            return "#eab308", "Moderate"
        if cong < 0.72:
            return "#f97316", "Heavy"
        return "#ef4444", "Severe Congestion"

    async def get_local_roads_and_facilities(self, lat: float, lon: float, radius_m: int = 3500) -> Dict[str, Any]:
        """
        Queries OpenStreetMap Overpass API for real named roads (with LineString coordinates)
        and real hospitals/fire stations around (lat, lon).
        """
        cache_key = f"overpass:{round(lat, 3)}:{round(lon, 3)}:{radius_m}"
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        overpass_query = f"""
        [out:json][timeout:10];
        (
          way["highway"~"motorway|trunk|primary|secondary|tertiary"]["name"](around:{radius_m},{lat},{lon});
          node["amenity"~"hospital|clinic|fire_station|police"](around:{radius_m + 1500},{lat},{lon});
          way["amenity"~"hospital|fire_station"](around:{radius_m + 1500},{lat},{lon});
        );
        out center geom 65;
        """

        roads: List[Dict[str, Any]] = []
        facilities: List[Dict[str, Any]] = []

        # Time-of-day diurnal multiplier for simulated road-segment flow
        ist_hour = int(((time.time() / 3600.0) + 5.5) % 24)
        rush = 0.28 if (8 <= ist_hour <= 11 or 17 <= ist_hour <= 21) else 0.10

        try:
            async with httpx.AsyncClient(timeout=11.0, headers=HEADERS) as client:
                resp = await client.post("https://overpass-api.de/api/interpreter", data={"data": overpass_query})
                if resp.status_code == 200:
                    elements = resp.json().get("elements", [])
                    for el in elements:
                        tags = el.get("tags", {})
                        if "highway" in tags and "geometry" in el:
                            coords = [[pt["lon"], pt["lat"]] for pt in el["geometry"]]
                            if len(coords) < 2:
                                continue
                            road_name = tags.get("name", "Unnamed Arterial Road")
                            hw = tags.get("highway", "secondary")
                            h_seed = int(hashlib.md5(f"{el['id']}:{road_name}".encode()).hexdigest()[:4], 16) / 65535.0
                            base_c = 0.22 if hw in {"motorway", "trunk", "primary"} else 0.14
                            cong = round(min(0.95, max(0.06, base_c + rush + (h_seed - 0.4) * 0.35)), 2)
                            color, label = self._traffic_color_for_congestion(cong)
                            free_speed = 60.0 if hw in {"motorway", "trunk"} else (45.0 if hw == "primary" else 35.0)
                            curr_speed = round(max(10.0, free_speed * (1.0 - 0.65 * cong)), 1)
                            roads.append(
                                {
                                    "id": el["id"],
                                    "name": road_name,
                                    "highway": hw,
                                    "congestion_level": cong,
                                    "condition": label,
                                    "color": color,
                                    "speed_kph": curr_speed,
                                    "free_flow_kph": free_speed,
                                    "data_origin": "Simulated flow on Observed OSM road geometry",
                                    "coordinates": coords,
                                }
                            )
                        elif "amenity" in tags:
                            pt = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
                            if pt.get("lat") and pt.get("lon"):
                                facilities.append(
                                    {
                                        "id": el["id"],
                                        "name": tags.get("name") or f"Public {tags['amenity'].replace('_', ' ').title()}",
                                        "facility_type": tags["amenity"],
                                        "lat": float(pt["lat"]),
                                        "lon": float(pt["lon"]),
                                        "source": "OpenStreetMap (Observed)",
                                    }
                                )
        except Exception as exc:
            logger.warning("Overpass API timeout/fallback at (%s, %s): %s", lat, lon, exc)

        # Deduplicate roads by name and cap at 35 cleanest arterial segments
        seen_roads = set()
        unique_roads = []
        for r in roads:
            if r["name"] not in seen_roads:
                seen_roads.add(r["name"])
                unique_roads.append(r)
            if len(unique_roads) >= 35:
                break

        result = {
            "roads_count": len(unique_roads),
            "facilities_count": len(facilities),
            "roads": unique_roads,
            "facilities": facilities[:25],
            "source": "OpenStreetMap Overpass API",
        }
        return self._set_cached(cache_key, result)

    async def compute_osrm_route(
        self,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
        alternatives: bool = True,
    ) -> Dict[str, Any]:
        """
        Computes real road-network routing geometry and travel time using the public OSRM engine.
        """
        url = (
            f"https://router.project-osrm.org/route/v1/driving/"
            f"{start_lon},{start_lat};{end_lon},{end_lat}"
        )
        try:
            async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
                resp = await client.get(
                    url,
                    params={
                        "overview": "full",
                        "geometries": "geojson",
                        "alternatives": "true" if alternatives else "false",
                        "steps": "false",
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    routes_out = []
                    for idx, rt in enumerate(data.get("routes", [])):
                        routes_out.append(
                            {
                                "route_index": idx,
                                "label": "Primary Recommended Route" if idx == 0 else f"Alternative Route #{idx}",
                                "color": "#ef4444" if idx == 0 else "#3b82f6",
                                "distance_m": round(float(rt.get("distance", 0.0)), 1),
                                "duration_s": int(round(float(rt.get("duration", 0.0)))),
                                "geometry": rt.get("geometry"),
                            }
                        )
                    if routes_out:
                        return {"routes": routes_out, "source": "OSRM Road Routing Engine"}
        except Exception as exc:
            logger.warning("OSRM routing fallback: %s", exc)

        # Fallback 2-point polyline if OSRM is unreachable
        return {
            "routes": [
                {
                    "route_index": 0,
                    "label": "Direct Corridor Estimate",
                    "color": "#ef4444",
                    "distance_m": 2200.0,
                    "duration_s": 240,
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[start_lon, start_lat], [end_lon, end_lat]],
                    },
                }
            ],
            "source": "Fallback Spatial Estimate",
        }


india_geo_service = IndiaGeospatialService()
