import json
import logging
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List

import geopandas as gpd
import httpx
import networkx as nx
import osmnx as ox
import pandas as pd
from geoalchemy2.shape import from_shape
from shapely.geometry import LineString, Point, Polygon, box
from sqlalchemy.orm import Session

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.database.models import (
    City,
    DataSourceHealth,
    GeographicalZone,
    Intersection,
    PublicFacility,
    Road,
)

logger = logging.getLogger("aui.osm")

# Note: OSMnx v2.0 appends '/interpreter' automatically to ox.settings.overpass_url!
OVERPASS_BASE_URLS = [
    "https://overpass-api.de/api",
    "https://maps.mail.ru/osm/tools/overpass/api",
]

GEOFABRIK_NORTH_INDIA_PBF = "https://download.geofabrik.de/asia/india/northern-zone-latest.osm.pbf"

ox.settings.use_cache = True
ox.settings.cache_folder = str(PROJECT_ROOT / "data" / "raw" / "osmnx_cache")
ox.settings.timeout = 90
ox.settings.overpass_rate_limit = True


def _fetch_with_mirror_failover(fn: Callable[[], Any], label: str) -> Any:
    last_exc: Exception | None = None
    for base_url in OVERPASS_BASE_URLS:
        try:
            ox.settings.overpass_url = base_url
            logger.info("Fetching %s via %s/interpreter ...", label, base_url)
            return fn()
        except Exception as exc:
            last_exc = exc
            logger.warning("Overpass endpoint %s failed for %s: %s", base_url, label, exc)
            time.sleep(2)
    raise RuntimeError(f"Overpass endpoints failed for {label}: {last_exc}") from last_exc


def _ingest_from_geofabrik_pbf(pbf_path: Path, bbox_tuple: tuple[float, float, float, float]) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Extract real Chandigarh roads, intersections, and facilities directly from a local Geofabrik .osm.pbf file."""
    west, south, east, north = bbox_tuple
    logger.info("Reading real OSM features from local PBF extract: %s", pbf_path)

    lines_gdf = gpd.read_file(pbf_path, layer="lines", bbox=bbox_tuple)
    driveable = {
        "motorway", "trunk", "primary", "secondary", "tertiary",
        "unclassified", "residential", "motorway_link", "trunk_link",
        "primary_link", "secondary_link", "tertiary_link", "living_street",
    }
    roads_gdf = lines_gdf[lines_gdf["highway"].isin(driveable)].copy()

    # Build intersection nodes from road endpoints & degree >= 3 junctions
    endpoint_counts: Dict[tuple[float, float], int] = {}
    for geom in roads_gdf.geometry:
        if geom is None or geom.geom_type != "LineString":
            continue
        coords = list(geom.coords)
        for pt in (coords[0], coords[-1]):
            key = (round(pt[0], 6), round(pt[1], 6))
            endpoint_counts[key] = endpoint_counts.get(key, 0) + 1

    node_records = []
    for idx, ((lon, lat), deg) in enumerate(endpoint_counts.items()):
        node_records.append({
            "osm_node_id": f"pbf_node_{idx}",
            "has_traffic_signal": deg >= 4,
            "geometry": Point(lon, lat),
        })
    nodes_gdf = gpd.GeoDataFrame(node_records, crs="EPSG:4326")

    points_gdf = gpd.read_file(pbf_path, layer="points", bbox=bbox_tuple)
    pois_gdf = points_gdf[
        points_gdf["other_tags"].fillna("").str.contains(
            "hospital|clinic|fire_station|police|water_works|reservoir|substation", regex=True
        )
    ].copy()
    return nodes_gdf, roads_gdf, pois_gdf


def _parse_lanes(val: Any) -> int:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return 2
    if isinstance(val, list):
        val = val[0]
    try:
        return max(1, int(str(val).split(";")[0].strip()))
    except (ValueError, TypeError):
        return 2


def _parse_maxspeed(val: Any, highway_type: str) -> float:
    defaults = {
        "motorway": 80.0,
        "trunk": 65.0,
        "primary": 50.0,
        "secondary": 45.0,
        "tertiary": 40.0,
        "residential": 30.0,
    }
    default_speed = defaults.get(highway_type, 40.0)
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return default_speed
    if isinstance(val, list):
        val = val[0]
    try:
        cleaned = "".join(ch for ch in str(val).split(";")[0] if ch.isdigit() or ch == ".")
        return float(cleaned) if cleaned else default_speed
    except (ValueError, TypeError):
        return default_speed


def _compute_flood_susceptibility(lat: float, lon: float, zones: List[Dict[str, Any]]) -> float:
    weighted_sum = 0.0
    weight_total = 0.0
    for z in zones:
        z_lat, z_lon = z["center"]
        dist_deg = math.hypot(lat - z_lat, lon - z_lon)
        w = 1.0 / max(dist_deg, 0.003) ** 2
        weighted_sum += w * float(z.get("flood_susceptibility", 0.2))
        weight_total += w
    return round(min(0.95, max(0.05, weighted_sum / max(weight_total, 1e-6))), 3)


def _build_zone_polygons(bbox: Dict[str, float], zones_cfg: List[Dict[str, Any]]) -> Dict[str, Polygon]:
    west, south, east, north = bbox["west"], bbox["south"], bbox["east"], bbox["north"]
    city_box = box(west, south, east, north)

    nx_grid, ny_grid = 40, 40
    dx = (east - west) / nx_grid
    dy = (north - south) / ny_grid

    zone_cells: Dict[str, List[Polygon]] = {z["code"]: [] for z in zones_cfg}
    for i in range(nx_grid):
        for j in range(ny_grid):
            x0 = west + i * dx
            y0 = south + j * dy
            cx = x0 + 0.5 * dx
            cy = y0 + 0.5 * dy
            nearest = min(
                zones_cfg,
                key=lambda z: math.hypot(cy - z["center"][0], cx - z["center"][1]),
            )
            zone_cells[nearest["code"]].append(box(x0, y0, x0 + dx, y0 + dy))

    polygons: Dict[str, Polygon] = {}
    for code, cells in zone_cells.items():
        if cells:
            merged = cells[0]
            for c in cells[1:]:
                merged = merged.union(c)
            polygons[code] = merged.intersection(city_box)
        else:
            polygons[code] = city_box
    return polygons


def ingest_city_geospatial_data(db: Session, force_refresh: bool = False) -> Dict[str, Any]:
    """Fetch real OpenStreetMap road network, intersections, facilities & zones into PostGIS."""
    settings = get_settings()
    cfg = settings.load_city_config()
    city_meta = cfg["city"]
    bbox = city_meta["bbox"]
    zones_cfg = cfg["zones"]

    west, south, east, north = bbox["west"], bbox["south"], bbox["east"], bbox["north"]
    bbox_tuple = (west, south, east, north)

    city = db.query(City).filter(City.name == city_meta["name"]).first()
    if not city:
        city = City(
            name=city_meta["name"],
            state=city_meta["state"],
            country=city_meta["country"],
            timezone_name=city_meta["timezone"],
            center_lat=city_meta["center"]["latitude"],
            center_lon=city_meta["center"]["longitude"],
            bbox_geom=from_shape(box(west, south, east, north), srid=4326),
            config_json=cfg,
        )
        db.add(city)
        db.flush()

    existing_roads = db.query(Road).filter(Road.city_id == city.id).count()
    if existing_roads > 0 and not force_refresh:
        logger.info("Geospatial topology already cached in PostGIS (%d roads).", existing_roads)
        return {
            "status": "already_populated",
            "city": city.name,
            "roads": existing_roads,
            "intersections": db.query(Intersection).filter(Intersection.city_id == city.id).count(),
            "facilities": db.query(PublicFacility).filter(PublicFacility.city_id == city.id).count(),
            "zones": db.query(GeographicalZone).filter(GeographicalZone.city_id == city.id).count(),
        }

    if force_refresh:
        db.query(Road).filter(Road.city_id == city.id).delete()
        db.query(Intersection).filter(Intersection.city_id == city.id).delete()
        db.query(PublicFacility).filter(PublicFacility.city_id == city.id).delete()
        db.query(GeographicalZone).filter(GeographicalZone.city_id == city.id).delete()
        db.flush()

    zone_polys = _build_zone_polygons(bbox, zones_cfg)
    for z in zones_cfg:
        poly = zone_polys[z["code"]]
        if poly.geom_type == "MultiPolygon":
            poly = max(poly.geoms, key=lambda g: g.area)
        db.add(
            GeographicalZone(
                city_id=city.id,
                zone_code=z["code"],
                name=z["name"],
                zone_type=z["type"],
                population_est=z["population_est"],
                center_lat=z["center"][0],
                center_lon=z["center"][1],
                base_energy_mw=z["base_energy_mw"],
                base_water_m3h=z["base_water_m3h"],
                flood_susceptibility=z["flood_susceptibility"],
                geom=from_shape(poly, srid=4326),
            )
        )
    db.flush()

    start_ts = datetime.now(timezone.utc)
    raw_dir = PROJECT_ROOT / "data" / "raw"
    graphml_path = raw_dir / f"{city.name.lower()}_drive.graphml"
    facilities_cache = raw_dir / f"{city.name.lower()}_facilities.geojson"
    pbf_candidates = list(raw_dir.glob("*.osm.pbf"))

    source_used = "OpenStreetMap_Overpass"

    # Strategy 1: Local GraphML cache or Geofabrik .osm.pbf file if placed in data/raw/
    if pbf_candidates and (force_refresh or not graphml_path.exists()):
        source_used = f"Geofabrik_PBF ({pbf_candidates[0].name})"
        nodes_pbf, edges_gdf, pois_pbf = _ingest_from_geofabrik_pbf(pbf_candidates[0], bbox_tuple)
        intersection_objs = [
            Intersection(
                city_id=city.id,
                osm_node_id=row["osm_node_id"],
                has_traffic_signal=bool(row["has_traffic_signal"]),
                sumo_junction_id=row["osm_node_id"],
                geom=from_shape(row.geometry, srid=4326),
            )
            for _, row in nodes_pbf.iterrows()
        ]
        db.bulk_save_objects(intersection_objs)
        pois_gdf = pois_pbf
    else:
        if graphml_path.exists() and not force_refresh:
            logger.info("Loading cached OSM road graph from %s", graphml_path)
            G = ox.load_graphml(graphml_path)
        else:
            G = _fetch_with_mirror_failover(
                lambda: ox.graph_from_bbox(
                    bbox=bbox_tuple,
                    network_type="drive",
                    simplify=True,
                    retain_all=False,
                ),
                label=f"{city.name} road network",
            )
            ox.save_graphml(G, graphml_path)

        nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)
        intersection_objs = []
        for node_id, row in nodes_gdf.iterrows():
            highway_tag = str(row.get("highway", ""))
            has_signal = "traffic_signals" in highway_tag
            pt = Point(float(row["x"]), float(row["y"]))
            intersection_objs.append(
                Intersection(
                    city_id=city.id,
                    osm_node_id=str(node_id),
                    has_traffic_signal=has_signal,
                    sumo_junction_id=str(node_id),
                    geom=from_shape(pt, srid=4326),
                )
            )
        db.bulk_save_objects(intersection_objs)

        tags = {
            "amenity": ["hospital", "clinic", "fire_station", "police"],
            "man_made": ["water_works", "reservoir_covered", "water_tower"],
            "power": ["substation"],
        }
        if facilities_cache.exists() and not force_refresh:
            pois_gdf = gpd.read_file(facilities_cache)
        else:
            pois_gdf = _fetch_with_mirror_failover(
                lambda: ox.features_from_bbox(bbox=bbox_tuple, tags=tags),
                label=f"{city.name} public facilities",
            )
            if not pois_gdf.empty:
                pois_export = pois_gdf.reset_index()
                keep_cols = [c for c in ["osmid", "name", "amenity", "man_made", "power", "geometry"] if c in pois_export.columns]
                pois_export[keep_cols].to_file(facilities_cache, driver="GeoJSON")

    road_objs = []
    for idx, row in edges_gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.geom_type != "LineString":
            continue
        hw = row.get("highway", "unclassified")
        if isinstance(hw, list):
            hw = hw[0]
        hw = str(hw)
        name_val = row.get("name", "Unnamed Road")
        if isinstance(name_val, list):
            name_val = " / ".join(str(x) for x in name_val)
        if name_val is None or (isinstance(name_val, float) and math.isnan(name_val)):
            name_val = f"Sector Road ({hw})"

        osmid_val = row.get("osmid", row.get("osm_id", f"edge_{idx}"))
        if isinstance(osmid_val, list):
            osmid_val = str(osmid_val[0])

        centroid = geom.centroid
        flood_risk = _compute_flood_susceptibility(centroid.y, centroid.x, zones_cfg)
        length_val = float(row["length"]) if "length" in row and pd.notna(row["length"]) else float(geom.length * 111320.0)

        road_objs.append(
            Road(
                city_id=city.id,
                osm_way_id=str(osmid_val),
                name=str(name_val)[:195],
                highway_type=hw[:60],
                lanes=_parse_lanes(row.get("lanes")),
                maxspeed_kph=_parse_maxspeed(row.get("maxspeed"), hw),
                length_m=length_val,
                flood_susceptibility=flood_risk,
                geom=from_shape(geom, srid=4326),
            )
        )
    db.bulk_save_objects(road_objs)

    facility_objs = []
    if not pois_gdf.empty:
        pois_reset = pois_gdf.reset_index()
        for _, row in pois_reset.iterrows():
            geom = row.geometry
            if geom is None:
                continue
            pt = geom if geom.geom_type == "Point" else geom.centroid

            other_tags = str(row.get("other_tags", "")) if pd.notna(row.get("other_tags")) else ""
            amenity = str(row.get("amenity", "")) if pd.notna(row.get("amenity")) else ""
            man_made = str(row.get("man_made", "")) if pd.notna(row.get("man_made")) else ""
            power = str(row.get("power", "")) if pd.notna(row.get("power")) else ""

            if amenity in ("hospital", "clinic") or "hospital" in other_tags or "clinic" in other_tags:
                f_type, cap = "hospital", 250
            elif amenity == "fire_station" or "fire_station" in other_tags:
                f_type, cap = "fire_station", 12
            elif amenity == "police" or "police" in other_tags:
                f_type, cap = "police_station", 40
            elif man_made in ("water_works", "reservoir_covered", "water_tower") or "water_works" in other_tags:
                f_type, cap = "water_infrastructure", 1500
            elif power == "substation" or "substation" in other_tags:
                f_type, cap = "power_substation", 80
            else:
                continue

            raw_name = row.get("name")
            name_str = str(raw_name) if pd.notna(raw_name) and str(raw_name).strip() else f"{f_type.replace('_', ' ').title()}"
            osm_id_str = str(row.get("osmid", row.get("osm_id", "")))

            facility_objs.append(
                PublicFacility(
                    city_id=city.id,
                    osm_id=osm_id_str[:60] if osm_id_str else None,
                    facility_type=f_type,
                    name=name_str[:195],
                    capacity=cap,
                    metadata_json={"source": source_used, "attribution": "© OpenStreetMap contributors (ODbL)"},
                    geom=from_shape(Point(float(pt.x), float(pt.y)), srid=4326),
                )
            )
    db.bulk_save_objects(facility_objs)

    elapsed_ms = (datetime.now(timezone.utc) - start_ts).total_seconds() * 1000.0
    health = db.query(DataSourceHealth).filter(DataSourceHealth.provider_name == "OpenStreetMap_Overpass").first()
    if not health:
        health = DataSourceHealth(
            provider_name="OpenStreetMap_Overpass",
            category="geospatial",
            endpoint_url=ox.settings.overpass_url,
        )
        db.add(health)
    health.status = "online"
    health.endpoint_url = source_used
    health.last_checked_at = datetime.now(timezone.utc)
    health.last_success_at = datetime.now(timezone.utc)
    health.last_error_msg = None
    health.latency_ms = round(elapsed_ms, 1)

    db.commit()
    summary = {
        "status": "ingested",
        "city": city.name,
        "source": source_used,
        "zones": len(zones_cfg),
        "roads": len(road_objs),
        "intersections": len(intersection_objs),
        "facilities": len(facility_objs),
        "attribution": "© OpenStreetMap contributors (ODbL)",
    }
    logger.info("Geospatial ingestion complete: %s", json.dumps(summary))
    return summary
