from datetime import datetime, timezone
import logging
from typing import Any, Dict, List

import httpx
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.database.models import City, DataOrigin, QualityStatus, WeatherObservation
from backend.app.services.adapters.base import BaseDataAdapter, StandardizedRecord

logger = logging.getLogger("aui.adapters.open_meteo")


class OpenMeteoWeatherAdapter(BaseDataAdapter):
    """
    Free, keyless live & forecast weather adapter using Open-Meteo API.
    License: CC-BY 4.0 (Non-commercial/academic use, 10,000 calls/day).
    """

    provider_name = "OpenMeteo_Weather"
    category = "weather"

    def __init__(self) -> None:
        self.settings = get_settings()
        self.endpoint_url = f"{self.settings.OPEN_METEO_BASE_URL}/forecast"

    def fetch_records(self, db: Session, city_cfg: Dict[str, Any]) -> List[StandardizedRecord]:
        zones = city_cfg["zones"]
        lats = ",".join(str(z["center"][0]) for z in zones)
        lons = ",".join(str(z["center"][1]) for z in zones)

        params = {
            "latitude": lats,
            "longitude": lons,
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,shortwave_radiation",
            "timezone": "UTC",
        }

        start_ts = datetime.now(timezone.utc)
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.get(self.endpoint_url, params=params)
                resp.raise_for_status()
                payload = resp.json()

            latency_ms = (datetime.now(timezone.utc) - start_ts).total_seconds() * 1000.0
            items = payload if isinstance(payload, list) else [payload]

            records: List[StandardizedRecord] = []
            for z, item in zip(zones, items):
                curr = item.get("current", {})
                obs_time_str = curr.get("time")
                if obs_time_str:
                    obs_dt = datetime.fromisoformat(obs_time_str).replace(tzinfo=timezone.utc)
                else:
                    obs_dt = datetime.now(timezone.utc)

                records.append(
                    StandardizedRecord(
                        domain="weather",
                        zone_code=z["code"],
                        station_name=f"OpenMeteo-Grid-{z['code']}",
                        latitude=float(z["center"][0]),
                        longitude=float(z["center"][1]),
                        observed_at=obs_dt,
                        metrics={
                            "temperature_c": float(curr.get("temperature_2m", 24.0)),
                            "humidity_pct": float(curr.get("relative_humidity_2m", 55.0)),
                            "precipitation_mm": float(curr.get("precipitation", 0.0)),
                            "wind_speed_kmh": float(curr.get("wind_speed_10m", 8.0)),
                            "solar_radiation_wm2": float(curr.get("shortwave_radiation", 0.0)),
                        },
                        units={
                            "temperature_c": "°C",
                            "humidity_pct": "%",
                            "precipitation_mm": "mm",
                            "wind_speed_kmh": "km/h",
                            "solar_radiation_wm2": "W/m²",
                        },
                        source_name="Open-Meteo Forecast API",
                        data_origin=DataOrigin.LIVE.value,
                        quality_status=QualityStatus.VALID.value,
                    )
                )

            self.record_health(db, status="online", latency_ms=latency_ms)
            return records

        except Exception as exc:
            logger.warning("Open-Meteo API unreachable (%s); activating stale-observation fallback.", exc)
            self.record_health(db, status="offline", error_msg=str(exc))
            return self._fallback_to_latest_valid(db, city_cfg)

    def _fallback_to_latest_valid(self, db: Session, city_cfg: Dict[str, Any]) -> List[StandardizedRecord]:
        """Never invent random weather: return latest cached DB observation marked STALE."""
        city_name = city_cfg["city"]["name"]
        city = db.query(City).filter(City.name == city_name).first()
        if not city:
            return []

        latest_rows = (
            db.query(WeatherObservation)
            .filter(WeatherObservation.city_id == city.id)
            .order_by(WeatherObservation.observed_at.desc())
            .limit(len(city_cfg["zones"]))
            .all()
        )
        fallback_records: List[StandardizedRecord] = []
        for idx, row in enumerate(latest_rows):
            z_cfg = city_cfg["zones"][idx % len(city_cfg["zones"])]
            fallback_records.append(
                StandardizedRecord(
                    domain="weather",
                    zone_code=z_cfg["code"],
                    station_name=f"Cached-{row.source_name}",
                    latitude=row.latitude,
                    longitude=row.longitude,
                    observed_at=row.observed_at,
                    metrics={
                        "temperature_c": row.temperature_c,
                        "humidity_pct": row.humidity_pct,
                        "precipitation_mm": row.precipitation_mm,
                        "wind_speed_kmh": row.wind_speed_kmh,
                        "solar_radiation_wm2": row.solar_radiation_wm2,
                    },
                    units={
                        "temperature_c": "°C",
                        "humidity_pct": "%",
                        "precipitation_mm": "mm",
                        "wind_speed_kmh": "km/h",
                        "solar_radiation_wm2": "W/m²",
                    },
                    source_name=row.source_name,
                    data_origin=DataOrigin.DELAYED.value,
                    quality_status=QualityStatus.STALE.value,
                )
            )
        return fallback_records
