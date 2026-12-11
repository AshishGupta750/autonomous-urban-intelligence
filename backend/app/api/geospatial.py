import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from geoalchemy2.functions import ST_AsGeoJSON
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.database.models import (
    City,
    GeographicalZone,
    Intersection,
    PublicFacility,
    Road,
)
from backend.app.database.session import get_db
from backend.app.services.osm_ingestion import ingest_city_geospatial_data

router = APIRouter(prefix="/api/v1/geo", tags=["Geospatial Digital Twin"])


def _get_active_city(db: Session) -> City:
    city_name = get_settings().load_city_config()["city"]["name"]
    city = db.query(City).filter(City.name == city_name).first()
    if not city:
        raise HTTPException(
            status_code=404,
            detail=f"City '{city_name}' not ingested yet. Run POST /api/v1/geo/ingest first.",
        )
    return city


@router.post("/ingest")
def trigger_osm_ingestion(
    force_refresh: bool = Query(False, description="Force re-fetch from OpenStreetMap Overpass API"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return ingest_city_geospatial_data(db=db, force_refresh=force_refresh)


@router.get("/zones")
def get_zones_geojson(db: Session = Depends(get_db)) -> Dict[str, Any]:
    city = _get_active_city(db)
    rows = (
        db.query(
            GeographicalZone.id,
            GeographicalZone.zone_code,
            GeographicalZone.name,
            GeographicalZone.zone_type,
            GeographicalZone.population_est,
            GeographicalZone.base_energy_mw,
            GeographicalZone.base_water_m3h,
            GeographicalZone.flood_susceptibility,
            ST_AsGeoJSON(GeographicalZone.geom).label("geojson"),
        )
        .filter(GeographicalZone.city_id == city.id)
        .all()
    )

    features = []
    for r in rows:
        if not r.geojson:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(r.geojson),
                "properties": {
                    "id": r.id,
                    "zone_code": r.zone_code,
                    "name": r.name,
                    "zone_type": r.zone_type,
                    "population_est": r.population_est,
                    "base_energy_mw": r.base_energy_mw,
                    "base_water_m3h": r.base_water_m3h,
                    "flood_susceptibility": r.flood_susceptibility,
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "metadata": {"city": city.name, "attribution": "© OpenStreetMap contributors"},
        "features": features,
    }


@router.get("/roads")
def get_roads_geojson(
    highway_type: Optional[str] = Query(None, description="Filter by OSM highway class (primary, secondary, etc.)"),
    min_flood_risk: float = Query(0.0, ge=0.0, le=1.0),
    limit: int = Query(1500, ge=10, le=5000),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    city = _get_active_city(db)
    query = db.query(
        Road.id,
        Road.osm_way_id,
        Road.name,
        Road.highway_type,
        Road.lanes,
        Road.maxspeed_kph,
        Road.length_m,
        Road.flood_susceptibility,
        ST_AsGeoJSON(Road.geom).label("geojson"),
    ).filter(Road.city_id == city.id, Road.flood_susceptibility >= min_flood_risk)

    if highway_type:
        query = query.filter(Road.highway_type == highway_type)

    rows = query.limit(limit).all()
    features = [
        {
            "type": "Feature",
            "geometry": json.loads(r.geojson),
            "properties": {
                "id": r.id,
                "osm_way_id": r.osm_way_id,
                "name": r.name,
                "highway_type": r.highway_type,
                "lanes": r.lanes,
                "maxspeed_kph": r.maxspeed_kph,
                "length_m": round(r.length_m, 1),
                "flood_susceptibility": r.flood_susceptibility,
            },
        }
        for r in rows
        if r.geojson
    ]

    return {
        "type": "FeatureCollection",
        "metadata": {"count": len(features), "attribution": "© OpenStreetMap contributors"},
        "features": features,
    }


@router.get("/intersections")
def get_intersections_geojson(
    signalized_only: bool = Query(False, description="Return only signalized intersections"),
    limit: int = Query(1000, ge=10, le=5000),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    city = _get_active_city(db)
    query = db.query(
        Intersection.id,
        Intersection.osm_node_id,
        Intersection.has_traffic_signal,
        Intersection.sumo_junction_id,
        ST_AsGeoJSON(Intersection.geom).label("geojson"),
    ).filter(Intersection.city_id == city.id)

    if signalized_only:
        query = query.filter(Intersection.has_traffic_signal.is_(True))

    rows = query.limit(limit).all()
    features = [
        {
            "type": "Feature",
            "geometry": json.loads(r.geojson),
            "properties": {
                "id": r.id,
                "osm_node_id": r.osm_node_id,
                "has_traffic_signal": r.has_traffic_signal,
                "sumo_junction_id": r.sumo_junction_id,
            },
        }
        for r in rows
        if r.geojson
    ]

    return {
        "type": "FeatureCollection",
        "metadata": {"count": len(features), "attribution": "© OpenStreetMap contributors"},
        "features": features,
    }


@router.get("/facilities")
def get_facilities_geojson(
    facility_type: Optional[str] = Query(
        None, description="hospital | fire_station | police_station | water_infrastructure | power_substation"
    ),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    city = _get_active_city(db)
    query = db.query(
        PublicFacility.id,
        PublicFacility.osm_id,
        PublicFacility.facility_type,
        PublicFacility.name,
        PublicFacility.capacity,
        ST_AsGeoJSON(PublicFacility.geom).label("geojson"),
    ).filter(PublicFacility.city_id == city.id)

    if facility_type:
        query = query.filter(PublicFacility.facility_type == facility_type)

    rows = query.all()
    features = [
        {
            "type": "Feature",
            "geometry": json.loads(r.geojson),
            "properties": {
                "id": r.id,
                "osm_id": r.osm_id,
                "facility_type": r.facility_type,
                "name": r.name,
                "capacity": r.capacity,
            },
        }
        for r in rows
        if r.geojson
    ]

    return {
        "type": "FeatureCollection",
        "metadata": {"count": len(features), "attribution": "© OpenStreetMap contributors"},
        "features": features,
    }
