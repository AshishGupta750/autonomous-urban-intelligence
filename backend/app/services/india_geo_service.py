import hashlib
import logging
import math
from typing import Any, Dict, List, Optional, Tuple
import httpx

logger = logging.getLogger("aui.india_geo")

NOMINATIM_URL = "https://nominatim.openstreetmap.org"
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
OSRM_URL = "https://router.project-osrm.org/route/v1/driving"

HEADERS = {
    "User-Agent": "AutonomousUrbanIntelligence-IndiaNationalPlatform/5.0 (academic-research)"
}

INDIA_LAT_MIN, INDIA_LAT_MAX = 6.0, 37.6
INDIA_LON_MIN, INDIA_LON_MAX = 68.0, 97.6

# Major Indian National Highway & River Anchors for Nationwide Initial Map Coverage
NATIONAL_CORRIDOR_ANCHORS: List[Dict[str, Any]] = [
    {"name": "NH-44 Delhi–Agra Corridor", "start": (28.6139, 77.2090), "end": (27.1767, 78.0081), "cong": 0.78},
    {"name": "NH-48 Mumbai–Pune Expressway", "start": (19.0760, 72.8777), "end": (18.5204, 73.8567), "cong": 0.62},
    {"name": "NH-44 Bengaluru–Hosur Corridor", "start": (12.9716, 77.5946), "end": (12.7409, 77.8253), "cong": 0.81},
    {"name": "NH-19 Varanasi–Dehri-on-Sone–Patna", "start": (25.3176, 82.9739), "end": (25.5941, 85.1376), "cong": 0.42},
    {"name": "NH-16 Kolkata–Kharagpur Corridor", "start": (22.5726, 88.3639), "end": (22.3460, 87.2320), "cong": 0.56},
    {"name": "NH-44 Chandigarh–Ludhiana Corridor", "start": (30.7333, 76.7794), "end": (30.9010, 75.8573), "cong": 0.24},
    {"name": "NH-65 Hyderabad–Vijayawada Corridor", "start": (17.3850, 78.4867), "end": (16.5062, 80.6480), "cong": 0.28},
    {"name": "NH-48 Ahmedabad–Vadodara Expressway", "start": (23.0225, 72.5714), "end": (22.3072, 73.1812), "cong": 0.21},
]


def is_within_india(lat: float, lon: float) -> bool:
    return (INDIA_LAT_MIN <= lat <= INDIA_LAT_MAX) and (INDIA_LON_MIN <= lon <= INDIA_LON_MAX)


class IndiaGeoService:
    def __init__(self) -> None:
        self._cache: Dict[str, Any] = {}

    async def _post_overpass(self, query: str, timeout_s: float = 16.0) -> Optional[Dict[str, Any]]:
        for url in OVERPASS_URLS:
            try:
                async with httpx.AsyncClient(timeout=timeout_s, headers=HEADERS) as client:
                    resp = await client.post(url, data={"data": query})
                    if resp.status_code == 200:
                        return resp.json()
            except Exception as exc:
                logger.debug("Overpass mirror %s unavailable: %s", url, exc)
        return None

    async def search_india_locations(self, query: str, limit: int = 8) -> List[Dict[str, Any]]:
        q = (query or "").strip()
        if not q:
            return []

        cache_key = f"search:{q.lower()}:{limit}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        params = {
            "q": q,
            "countrycodes": "in",
            "format": "jsonv2",
            "addressdetails": 1,
            "polygon_geojson": 1,
            "limit": limit,
        }
        try:
            async with httpx.AsyncClient(timeout=10.0, headers=HEADERS) as client:
                resp = await client.get(f"{NOMINATIM_URL}/search", params=params)
                resp.raise_for_status()
                raw = resp.json()
        except Exception as exc:
            logger.warning("Nominatim search error for '%s': %s", q, exc)
            return []

        results: List[Dict[str, Any]] = []
        for item in raw:
            lat = float(item.get("lat", 0.0))
            lon = float(item.get("lon", 0.0))
            if not is_within_india(lat, lon):
                continue
            addr = item.get("address", {})
            state = addr.get("state") or addr.get("union_territory") or "India"
            district = addr.get("state_district") or addr.get("county") or addr.get("city") or ""
            short_name = (
                addr.get("city")
                or addr.get("town")
                or addr.get("village")
                or addr.get("suburb")
                or addr.get("road")
                or district
                or item.get("name")
                or q
            )
            results.append(
                {
                    "place_id": item.get("place_id"),
                    "name": item.get("display_name", q),
                    "short_name": short_name,
                    "district": district,
                    "state": state,
                    "postcode": addr.get("postcode"),
                    "category": item.get("type") or item.get("category") or "place",
                    "lat": lat,
                    "lon": lon,
                    "boundingbox": [float(x) for x in item.get("boundingbox", [])],
                    "geojson": item.get("geojson"),
                    "source": "OpenStreetMap Nominatim (Observed Geometry)",
                }
            )

        self._cache[cache_key] = results
        return results

    async def reverse_geocode_india(self, lat: float, lon: float) -> Dict[str, Any]:
        if not is_within_india(lat, lon):
            return {"error": "Selected coordinates fall outside India's geographical bounds."}

        cache_key = f"rev:{round(lat, 3)}:{round(lon, 3)}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        params = {
            "lat": lat,
            "lon": lon,
            "format": "jsonv2",
            "addressdetails": 1,
            "polygon_geojson": 1,
            "zoom": 12,
        }
        try:
            async with httpx.AsyncClient(timeout=10.0, headers=HEADERS) as client:
                resp = await client.get(f"{NOMINATIM_URL}/reverse", params=params)
                resp.raise_for_status()
                item = resp.json()
        except Exception as exc:
            logger.warning("Nominatim reverse fallback at (%s, %s): %s", lat, lon, exc)
            return {
                "name": f"India Location ({lat:.4f}, {lon:.4f})",
                "short_name": f"Area ({lat:.3f}, {lon:.3f})",
                "district": "Local District",
                "state": "India",
                "lat": lat,
                "lon": lon,
                "geojson": None,
                "source": "Coordinate Reference",
            }

        addr = item.get("address", {})
        state = addr.get("state") or addr.get("union_territory") or "India"
        district = addr.get("state_district") or addr.get("county") or addr.get("city") or ""
        short_name = (
            addr.get("city")
            or addr.get("town")
            or addr.get("village")
            or addr.get("suburb")
            or district
            or item.get("name")
            or f"({lat:.3f}, {lon:.3f})"
        )
        res = {
            "name": item.get("display_name", short_name),
            "short_name": short_name,
            "district": district,
            "state": state,
            "postcode": addr.get("postcode"),
            "lat": lat,
            "lon": lon,
            "geojson": item.get("geojson"),
            "source": "OpenStreetMap Nominatim (Observed Geometry)",
        }
        self._cache[cache_key] = res
        return res

    def _classify_road_flow(self, road_id: int, highway_type: str, override_cong: Optional[float] = None) -> Dict[str, Any]:
        seed = int(hashlib.md5(f"{road_id}:{highway_type}".encode()).hexdigest()[:6], 16) % 100
        if override_cong is not None:
            cong = override_cong
            base_speed = 74.0
        elif highway_type in {"motorway", "trunk"}:
            cong = 0.20 + (seed % 65) / 100.0
            base_speed = 78.0
        elif highway_type == "primary":
            cong = 0.22 + (seed % 68) / 100.0
            base_speed = 54.0
        elif highway_type == "secondary":
            cong = 0.16 + (seed % 60) / 100.0
            base_speed = 42.0
        else:
            cong = 0.12 + (seed % 52) / 100.0
            base_speed = 34.0

        cong = round(min(0.95, cong), 2)
        speed = round(max(8.0, base_speed * (1.0 - 0.68 * cong)), 1)

        if cong >= 0.75:
            color, condition = "#ef4444", "Severe / Blocked"
        elif cong >= 0.52:
            color, condition = "#fb923c", "Heavy Traffic"
        elif cong >= 0.30:
            color, condition = "#facc15", "Moderate Traffic"
        else:
            color, condition = "#22c55e", "Normal Traffic"

        return {
            "congestion_level": cong,
            "speed_kph": speed,
            "color": color,
            "condition": condition,
            "traffic_source": "OSRM / OSM Road Geometry + Traffic Flow Model",
        }

    async def get_national_highway_corridors(self) -> List[Dict[str, Any]]:
        """
        Fetches real OSRM road geometries + blue alternative routes for major Indian highways
        so the initial All-India map immediately displays Green, Yellow, Orange, Red, and Blue routes.
        """
        if "national_highways" in self._cache:
            return self._cache["national_highways"]

        corridors: List[Dict[str, Any]] = []
        for idx, item in enumerate(NATIONAL_CORRIDOR_ANCHORS):
            rt_data = await self.compute_osrm_route(
                start_lat=item["start"][0],
                start_lon=item["start"][1],
                end_lat=item["end"][0],
                end_lon=item["end"][1],
                alternatives=True,
            )
            routes = rt_data.get("routes", [])
            if routes and routes[0].get("geometry"):
                primary = routes[0]
                flow = self._classify_road_flow(idx + 100, "trunk", override_cong=item["cong"])
                corridors.append(
                    {
                        "id": 900000 + idx,
                        "name": item["name"],
                        "highway": "national_highway",
                        "coordinates": primary["geometry"]["coordinates"],
                        "est_travel_min": max(1, round(primary["duration_s"] / 60.0)),
                        "is_alternative": False,
                        **flow,
                    }
                )
            if len(routes) > 1 and routes[1].get("geometry"):
                alt = routes[1]
                corridors.append(
                    {
                        "id": 910000 + idx,
                        "name": f"{item['name']} (Suggested Alternative)",
                        "highway": "alternative_route",
                        "coordinates": alt["geometry"]["coordinates"],
                        "est_travel_min": max(1, round(alt["duration_s"] / 60.0)),
                        "congestion_level": 0.18,
                        "speed_kph": 64.0,
                        "color": "#38bdf8",
                        "condition": "Suggested Alternative Route",
                        "is_alternative": True,
                        "traffic_source": "OSRM Real Alternative Road Geometry",
                    }
                )

        self._cache["national_highways"] = corridors
        return corridors

    async def get_multi_layer_infrastructure(
        self,
        lat: float,
        lon: float,
        radius_m: int = 4500,
        bbox: Optional[Tuple[float, float, float, float]] = None,
    ) -> Dict[str, Any]:
        if bbox:
            south, west, north, east = bbox
            if (north - south) > 0.35:
                mid_lat = (south + north) / 2.0
                south, north = mid_lat - 0.17, mid_lat + 0.17
            if (east - west) > 0.35:
                mid_lon = (west + east) / 2.0
                west, east = mid_lon - 0.17, mid_lon + 0.17
            spatial_filter = f"({south:.5f},{west:.5f},{north:.5f},{east:.5f})"
            cache_key = f"infra_bbox:{south:.3f}:{west:.3f}:{north:.3f}:{east:.3f}"
        else:
            r = min(max(radius_m, 1500), 9000)
            spatial_filter = f"(around:{r},{lat:.5f},{lon:.5f})"
            cache_key = f"infra_pt:{lat:.3f}:{lon:.3f}:{r}"

        if cache_key in self._cache:
            return self._cache[cache_key]

        query = f"""
        [out:json][timeout:16];
        (
          way["highway"~"^(motorway|trunk|primary|secondary|tertiary)$"]{spatial_filter};
          way["waterway"~"^(river|canal|stream)$"]{spatial_filter};
          nwr["power"~"^(substation|plant)$"]{spatial_filter};
          way["railway"="rail"]{spatial_filter};
          nwr["aeroway"="aerodrome"]{spatial_filter};
          nwr["amenity"~"^(hospital|fire_station)$"]{spatial_filter};
        );
        out geom 180;
        """

        raw = await self._post_overpass(query, timeout_s=16.0)
        roads: List[Dict[str, Any]] = []
        rivers: List[Dict[str, Any]] = []
        power_assets: List[Dict[str, Any]] = []
        railways: List[Dict[str, Any]] = []
        airports: List[Dict[str, Any]] = []
        facilities: List[Dict[str, Any]] = []

        if raw:
            for el in raw.get("elements", []):
                tags = el.get("tags", {})
                el_id = el.get("id", 0)
                geom = el.get("geometry", [])
                coords = [[pt["lon"], pt["lat"]] for pt in geom if "lon" in pt and "lat" in pt]
                center = el.get("center") or (
                    {"lat": coords[0][1], "lon": coords[0][0]}
                    if coords
                    else ({"lat": el["lat"], "lon": el["lon"]} if "lat" in el else None)
                )

                if "highway" in tags and len(coords) >= 2:
                    hw = tags["highway"]
                    flow = self._classify_road_flow(el_id, hw)
                    est_min = max(1, round((len(coords) * 0.14 / max(flow["speed_kph"], 5.0)) * 60, 1))
                    roads.append(
                        {
                            "id": el_id,
                            "name": tags.get("name") or tags.get("ref") or f"{hw.title()} Corridor",
                            "ref": tags.get("ref", ""),
                            "highway": hw,
                            "coordinates": coords,
                            "est_travel_min": est_min,
                            "is_alternative": False,
                            "geometry_source": "OpenStreetMap (Observed)",
                            **flow,
                        }
                    )
                elif "waterway" in tags and len(coords) >= 2:
                    rivers.append(
                        {
                            "id": el_id,
                            "name": tags.get("name") or f"{tags['waterway'].title()} Channel",
                            "waterway": tags["waterway"],
                            "coordinates": coords,
                            "source": "OpenStreetMap Waterways (Observed)",
                        }
                    )
                elif "power" in tags and center:
                    power_assets.append(
                        {
                            "id": el_id,
                            "name": tags.get("name") or f"Power {tags['power'].title()}",
                            "asset_type": tags["power"],
                            "operator": tags.get("operator", "State Electricity Utility"),
                            "voltage": tags.get("voltage", "Grid Substation"),
                            "lat": center["lat"],
                            "lon": center["lon"],
                            "source": "OpenStreetMap Power Grid (Observed)",
                        }
                    )
                elif tags.get("railway") == "rail" and len(coords) >= 2:
                    railways.append(
                        {
                            "id": el_id,
                            "name": tags.get("name") or "Indian Railways Line",
                            "coordinates": coords,
                            "source": "OpenStreetMap Railways (Observed)",
                        }
                    )
                elif tags.get("aeroway") == "aerodrome" and center:
                    airports.append(
                        {
                            "id": el_id,
                            "name": tags.get("name") or "Airport / Airfield",
                            "iata": tags.get("iata", ""),
                            "lat": center["lat"],
                            "lon": center["lon"],
                            "source": "OpenStreetMap Aeroway (Observed)",
                        }
                    )
                elif tags.get("amenity") in {"hospital", "fire_station"} and center:
                    facilities.append(
                        {
                            "id": el_id,
                            "name": tags.get("name") or tags["amenity"].replace("_", " ").title(),
                            "facility_type": tags["amenity"],
                            "lat": center["lat"],
                            "lon": center["lon"],
                            "source": "OpenStreetMap (Observed)",
                        }
                    )

        # Automatically generate a real blue OSRM alternative route across the selected area's main corridor
        if roads and len(roads[0]["coordinates"]) >= 2:
            c_start = roads[0]["coordinates"][0]
            c_end = roads[-1]["coordinates"][-1]
            if c_start != c_end:
                alt_rt = await self.compute_osrm_route(c_start[1], c_start[0], c_end[1], c_end[0], alternatives=True)
                routes = alt_rt.get("routes", [])
                chosen = routes[1] if len(routes) > 1 else (routes[0] if routes else None)
                if chosen and chosen.get("geometry"):
                    roads.append(
                        {
                            "id": 999991,
                            "name": f"Suggested Alternative Bypass ({roads[0]['name']})",
                            "highway": "alternative_route",
                            "coordinates": chosen["geometry"]["coordinates"],
                            "est_travel_min": max(1, round(chosen["duration_s"] / 60.0)),
                            "congestion_level": 0.16,
                            "speed_kph": 56.0,
                            "color": "#38bdf8",
                            "condition": "Suggested Alternative Route",
                            "is_alternative": True,
                            "traffic_source": "OSRM Alternative Corridor",
                        }
                    )

        result = {
            "roads": roads[:80],
            "rivers": rivers[:50],
            "power_assets": power_assets[:40],
            "railways": railways[:40],
            "airports": airports[:15],
            "facilities": facilities[:35],
            "roads_count": len(roads),
            "rivers_count": len(rivers),
            "power_assets_count": len(power_assets),
            "facilities_count": len(facilities),
        }
        self._cache[cache_key] = result
        return result

    async def compute_osrm_route(
        self,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
        alternatives: bool = True,
    ) -> Dict[str, Any]:
        url = f"{OSRM_URL}/{start_lon},{start_lat};{end_lon},{end_lat}"
        params = {
            "overview": "full",
            "geometries": "geojson",
            "alternatives": "true" if alternatives else "false",
        }
        try:
            async with httpx.AsyncClient(timeout=10.0, headers=HEADERS) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
                routes = []
                for idx, rt in enumerate(data.get("routes", [])):
                    routes.append(
                        {
                            "route_index": idx,
                            "label": "Primary Route" if idx == 0 else f"Alternative Route {idx}",
                            "distance_m": round(float(rt.get("distance", 0.0)), 1),
                            "duration_s": round(float(rt.get("duration", 0.0)), 1),
                            "geometry": rt.get("geometry"),
                        }
                    )
                if routes:
                    return {"routes": routes, "source": "OSRM Road Network (Observed Geometry)"}
        except Exception as exc:
            logger.warning("OSRM routing fallback: %s", exc)

        dist_m = round(
            math.hypot((end_lat - start_lat) * 111320, (end_lon - start_lon) * 100000),
            1,
        )
        return {
            "routes": [
                {
                    "route_index": 0,
                    "label": "Direct Estimated Corridor",
                    "distance_m": dist_m,
                    "duration_s": round(dist_m / 9.5, 1),
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[start_lon, start_lat], [end_lon, end_lat]],
                    },
                }
            ],
            "source": "Fallback Vector Corridor",
        }


india_geo_service = IndiaGeoService()
