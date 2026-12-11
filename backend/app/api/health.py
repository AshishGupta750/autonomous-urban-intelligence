from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.database.models import (
    City,
    GeographicalZone,
    Intersection,
    PublicFacility,
    Road,
)
from backend.app.database.session import check_db_connection, get_db
from backend.app.schemas.common import CitySummaryResponse, HealthResponse

router = APIRouter(prefix="/api/v1", tags=["System & Health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    city_cfg = settings.load_city_config()
    db_ok, db_msg = check_db_connection()

    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        database_connected=db_ok,
        database_detail=db_msg,
        active_city=city_cfg["city"]["name"],
        advisory_only_mode=city_cfg["safety_constraints"]["advisory_only"],
        timestamp_utc=datetime.now(timezone.utc),
    )


@router.get("/city/summary", response_model=CitySummaryResponse)
def get_city_summary(db: Session = Depends(get_db)) -> CitySummaryResponse:
    settings = get_settings()
    city_cfg = settings.load_city_config()
    city_name = city_cfg["city"]["name"]

    city = db.query(City).filter(City.name == city_name).first()
    if not city:
        return CitySummaryResponse(
            city_name=city_name,
            state=city_cfg["city"]["state"],
            country=city_cfg["city"]["country"],
            center_lat=city_cfg["city"]["center"]["latitude"],
            center_lon=city_cfg["city"]["center"]["longitude"],
            zone_count=0,
            road_count=0,
            intersection_count=0,
            facility_count=0,
            zones=[],
        )

    zones = db.query(GeographicalZone).filter(GeographicalZone.city_id == city.id).all()
    road_count = db.query(func.count(Road.id)).filter(Road.city_id == city.id).scalar() or 0
    intersection_count = (
        db.query(func.count(Intersection.id)).filter(Intersection.city_id == city.id).scalar() or 0
    )
    facility_count = (
        db.query(func.count(PublicFacility.id)).filter(PublicFacility.city_id == city.id).scalar() or 0
    )

    return CitySummaryResponse(
        city_name=city.name,
        state=city.state,
        country=city.country,
        center_lat=city.center_lat,
        center_lon=city.center_lon,
        zone_count=len(zones),
        road_count=road_count,
        intersection_count=intersection_count,
        facility_count=facility_count,
        zones=[
            {
                "id": z.id,
                "zone_code": z.zone_code,
                "name": z.name,
                "zone_type": z.zone_type,
                "population_est": z.population_est,
                "center_lat": z.center_lat,
                "center_lon": z.center_lon,
                "base_energy_mw": z.base_energy_mw,
                "base_water_m3h": z.base_water_m3h,
                "flood_susceptibility": z.flood_susceptibility,
            }
            for z in zones
        ],
    )
