import logging
from typing import Any, Dict

from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.database.models import (
    City,
    EnergyObservation,
    EnvironmentalMeasurement,
    GeographicalZone,
    WaterObservation,
    WeatherObservation,
)
from backend.app.services.adapters.grid_water_sim import CalibratedGridWaterAdapter
from backend.app.services.adapters.open_meteo import OpenMeteoWeatherAdapter
from backend.app.services.adapters.openaq import OpenAQAirQualityAdapter

logger = logging.getLogger("aui.ingestion")


def run_telemetry_ingestion_cycle(db: Session) -> Dict[str, Any]:
    """Execute one full multi-source ingestion cycle and persist provenance-tagged records."""
    settings = get_settings()
    city_cfg = settings.load_city_config()
    city_name = city_cfg["city"]["name"]

    city = db.query(City).filter(City.name == city_name).first()
    if not city:
        raise RuntimeError(f"City '{city_name}' must be ingested into PostGIS first (run scripts/ingest_city_geo.py).")

    zones = db.query(GeographicalZone).filter(GeographicalZone.city_id == city.id).all()
    zone_map = {z.zone_code: z for z in zones}

    # 1. Weather (Open-Meteo Live API with Stale Fallback)
    weather_adapter = OpenMeteoWeatherAdapter()
    weather_records = weather_adapter.fetch_records(db, city_cfg)
    weather_by_zone: Dict[str, Dict[str, float]] = {}

    for rec in weather_records:
        z = zone_map.get(rec.zone_code or "")
        weather_by_zone[rec.zone_code or ""] = rec.metrics
        db.add(
            WeatherObservation(
                city_id=city.id,
                zone_id=z.id if z else None,
                observed_at=rec.observed_at,
                latitude=rec.latitude,
                longitude=rec.longitude,
                temperature_c=rec.metrics["temperature_c"],
                humidity_pct=rec.metrics["humidity_pct"],
                precipitation_mm=rec.metrics["precipitation_mm"],
                wind_speed_kmh=rec.metrics["wind_speed_kmh"],
                solar_radiation_wm2=rec.metrics["solar_radiation_wm2"],
                source_name=rec.source_name,
                data_origin=rec.data_origin,
                quality_status=rec.quality_status,
            )
        )

    # 2. Air Quality (OpenAQ v3 Live API with CPCB Fallback)
    aq_adapter = OpenAQAirQualityAdapter()
    aq_records = aq_adapter.fetch_records(db, city_cfg)
    for rec in aq_records:
        z = zone_map.get(rec.zone_code or "")
        db.add(
            EnvironmentalMeasurement(
                zone_id=z.id if z else None,
                station_name=rec.station_name,
                latitude=rec.latitude,
                longitude=rec.longitude,
                observed_at=rec.observed_at,
                pm25=rec.metrics.get("pm25"),
                pm10=rec.metrics.get("pm10"),
                no2=rec.metrics.get("no2"),
                co=rec.metrics.get("co"),
                aqi_index=rec.metrics["aqi_index"],
                source_name=rec.source_name,
                data_origin=rec.data_origin,
                quality_status=rec.quality_status,
            )
        )

    # 3. Weather-Coupled Calibrated Energy & Water Telemetry (Explicitly Simulated)
    utility_adapter = CalibratedGridWaterAdapter()
    utility_records = utility_adapter.fetch_records(db, city_cfg, weather_by_zone=weather_by_zone)
    energy_count = 0
    water_count = 0

    for rec in utility_records:
        z = zone_map.get(rec.zone_code or "")
        if not z:
            continue
        if rec.domain == "energy":
            energy_count += 1
            db.add(
                EnergyObservation(
                    zone_id=z.id,
                    observed_at=rec.observed_at,
                    demand_mw=rec.metrics["demand_mw"],
                    capacity_mw=rec.metrics["capacity_mw"],
                    load_factor=rec.metrics["load_factor"],
                    renewable_share_pct=rec.metrics["renewable_share_pct"],
                    anomaly_score=rec.metrics["anomaly_score"],
                    source_name=rec.source_name,
                    data_origin=rec.data_origin,
                    quality_status=rec.quality_status,
                )
            )
        elif rec.domain == "water":
            water_count += 1
            db.add(
                WaterObservation(
                    zone_id=z.id,
                    observed_at=rec.observed_at,
                    demand_m3h=rec.metrics["demand_m3h"],
                    supply_m3h=rec.metrics["supply_m3h"],
                    reservoir_level_pct=rec.metrics["reservoir_level_pct"],
                    pressure_bar=rec.metrics["pressure_bar"],
                    leakage_suspicion_score=rec.metrics["leakage_suspicion_score"],
                    source_name=rec.source_name,
                    data_origin=rec.data_origin,
                    quality_status=rec.quality_status,
                )
            )

    db.commit()
    return {
        "city": city.name,
        "weather_records": len(weather_records),
        "weather_origin": weather_records[0].data_origin if weather_records else "none",
        "air_quality_records": len(aq_records),
        "air_quality_origin": aq_records[0].data_origin if aq_records else "none",
        "energy_records": energy_count,
        "water_records": water_count,
    }
