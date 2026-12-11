from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.models import (
    DataSourceHealth,
    EnergyObservation,
    EnvironmentalMeasurement,
    GeographicalZone,
    WaterObservation,
    WeatherObservation,
)
from backend.app.database.session import get_db
from backend.app.services.ingestion_orchestrator import run_telemetry_ingestion_cycle

router = APIRouter(prefix="/api/v1/telemetry", tags=["Real-Time Telemetry & Provenance"])


@router.post("/ingest")
def trigger_telemetry_ingestion(db: Session = Depends(get_db)) -> Dict[str, Any]:
    return run_telemetry_ingestion_cycle(db)


@router.get("/sources/health")
def get_data_source_health(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(DataSourceHealth).order_by(DataSourceHealth.provider_name).all()
    return [
        {
            "provider_name": r.provider_name,
            "category": r.category,
            "endpoint_url": r.endpoint_url,
            "status": r.status,
            "last_checked_at": r.last_checked_at,
            "last_success_at": r.last_success_at,
            "last_error_msg": r.last_error_msg,
            "latency_ms": r.latency_ms,
        }
        for r in rows
    ]


@router.get("/latest")
def get_latest_city_telemetry(db: Session = Depends(get_db)) -> Dict[str, Any]:
    zones = db.query(GeographicalZone).order_by(GeographicalZone.zone_code).all()
    zone_snapshots = []

    for z in zones:
        w = (
            db.query(WeatherObservation)
            .filter(WeatherObservation.zone_id == z.id)
            .order_by(WeatherObservation.observed_at.desc(), WeatherObservation.id.desc())
            .first()
        )
        env = (
            db.query(EnvironmentalMeasurement)
            .filter(EnvironmentalMeasurement.zone_id == z.id)
            .order_by(EnvironmentalMeasurement.observed_at.desc(), EnvironmentalMeasurement.id.desc())
            .first()
        )
        en = (
            db.query(EnergyObservation)
            .filter(EnergyObservation.zone_id == z.id)
            .order_by(EnergyObservation.observed_at.desc(), EnergyObservation.id.desc())
            .first()
        )
        wt = (
            db.query(WaterObservation)
            .filter(WaterObservation.zone_id == z.id)
            .order_by(WaterObservation.observed_at.desc(), WaterObservation.id.desc())
            .first()
        )

        zone_snapshots.append(
            {
                "zone_code": z.zone_code,
                "zone_name": z.name,
                "zone_type": z.zone_type,
                "weather": {
                    "temperature_c": w.temperature_c,
                    "humidity_pct": w.humidity_pct,
                    "precipitation_mm": w.precipitation_mm,
                    "wind_speed_kmh": w.wind_speed_kmh,
                    "source_name": w.source_name,
                    "data_origin": w.data_origin,
                    "quality_status": w.quality_status,
                    "observed_at": w.observed_at,
                }
                if w
                else None,
                "environment": {
                    "pm25": env.pm25,
                    "pm10": env.pm10,
                    "aqi_index": env.aqi_index,
                    "source_name": env.source_name,
                    "data_origin": env.data_origin,
                    "quality_status": env.quality_status,
                    "observed_at": env.observed_at,
                }
                if env
                else None,
                "energy": {
                    "demand_mw": en.demand_mw,
                    "capacity_mw": en.capacity_mw,
                    "load_factor": en.load_factor,
                    "renewable_share_pct": en.renewable_share_pct,
                    "source_name": en.source_name,
                    "data_origin": en.data_origin,
                    "quality_status": en.quality_status,
                    "observed_at": en.observed_at,
                }
                if en
                else None,
                "water": {
                    "demand_m3h": wt.demand_m3h,
                    "supply_m3h": wt.supply_m3h,
                    "reservoir_level_pct": wt.reservoir_level_pct,
                    "pressure_bar": wt.pressure_bar,
                    "source_name": wt.source_name,
                    "data_origin": wt.data_origin,
                    "quality_status": wt.quality_status,
                    "observed_at": wt.observed_at,
                }
                if wt
                else None,
            }
        )

    return {"zones": zone_snapshots}
