from datetime import datetime, timezone
import math
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.app.database.models import DataOrigin, QualityStatus
from backend.app.services.adapters.base import BaseDataAdapter, StandardizedRecord


class CalibratedGridWaterAdapter(BaseDataAdapter):
    """
    Physics-informed, weather-coupled Energy & Water Telemetry Adapter.
    Explicitly tagged data_origin='simulated' because municipal SCADA feeds in India
    are not publicly exposed via open REST APIs.
    Calibrated using CEA Northern Region diurnal load curves & India-WRIS seasonal hydrographs.
    """

    provider_name = "CEA_IndiaWRIS_Calibrated_Twin"
    category = "utility_simulation"
    endpoint_url = "local://physics-twin/energy-water"

    def fetch_records(
        self,
        db: Session,
        city_cfg: Dict[str, Any],
        weather_by_zone: Dict[str, Dict[str, float]] | None = None,
    ) -> List[StandardizedRecord]:
        now_utc = datetime.now(timezone.utc)
        # Convert to IST (UTC+5:30) for realistic diurnal demand curve
        ist_hour = (now_utc.hour + 5 + (now_utc.minute + 30) / 60.0) % 24.0

        # Double-peak Indian urban electricity curve (morning 10:00 + evening 20:00)
        diurnal_elec = (
            0.82
            + 0.16 * math.exp(-((ist_hour - 10.5) ** 2) / 6.0)
            + 0.22 * math.exp(-((ist_hour - 20.0) ** 2) / 7.5)
        )

        # Morning (07:30) & Evening (19:00) municipal water supply peaks
        diurnal_water = (
            0.75
            + 0.30 * math.exp(-((ist_hour - 7.5) ** 2) / 4.5)
            + 0.20 * math.exp(-((ist_hour - 19.0) ** 2) / 5.0)
        )

        records: List[StandardizedRecord] = []
        for z in city_cfg["zones"]:
            z_code = z["code"]
            w = (weather_by_zone or {}).get(z_code, {})
            temp_c = float(w.get("temperature_c", 22.0))
            solar_wm2 = float(w.get("solar_radiation_wm2", 0.0))
            precip_mm = float(w.get("precipitation_mm", 0.0))

            # Thermal cooling/heating elasticity relative to 22°C comfort band
            thermal_factor = 1.0 + 0.018 * max(0.0, temp_c - 24.0) + 0.012 * max(0.0, 14.0 - temp_c)

            base_mw = float(z["base_energy_mw"])
            demand_mw = round(base_mw * diurnal_elec * thermal_factor, 2)
            capacity_mw = round(base_mw * 1.38, 2)
            load_factor = round(min(1.05, demand_mw / capacity_mw), 3)
            renewable_pct = round(min(42.0, 11.5 + (solar_wm2 / 850.0) * 26.0), 1)

            records.append(
                StandardizedRecord(
                    domain="energy",
                    zone_code=z_code,
                    station_name=f"Substation-Twin-{z_code}",
                    latitude=float(z["center"][0]),
                    longitude=float(z["center"][1]),
                    observed_at=now_utc,
                    metrics={
                        "demand_mw": demand_mw,
                        "capacity_mw": capacity_mw,
                        "load_factor": load_factor,
                        "renewable_share_pct": renewable_pct,
                        "anomaly_score": 0.0,
                    },
                    units={"demand_mw": "MW", "capacity_mw": "MW", "load_factor": "ratio", "renewable_share_pct": "%"},
                    source_name="CEA Northern Grid Calibrated Model (Weather-Coupled)",
                    data_origin=DataOrigin.SIMULATED.value,
                    quality_status=QualityStatus.VALID.value,
                )
            )

            base_w = float(z["base_water_m3h"])
            water_temp_mult = 1.0 + 0.012 * max(0.0, temp_c - 22.0)
            demand_m3h = round(base_w * diurnal_water * water_temp_mult, 1)
            supply_m3h = round(demand_m3h * 1.03, 1)
            # Sukhna/Kajauli canal reservoir level boosted slightly by active rainfall
            reservoir_pct = round(min(98.0, 74.5 + precip_mm * 0.4 - 0.15 * max(0.0, temp_c - 25.0)), 1)
            pressure_bar = round(max(2.1, 3.6 - 0.45 * (demand_m3h / max(base_w, 1.0))), 2)

            records.append(
                StandardizedRecord(
                    domain="water",
                    zone_code=z_code,
                    station_name=f"WaterWorks-Twin-{z_code}",
                    latitude=float(z["center"][0]),
                    longitude=float(z["center"][1]),
                    observed_at=now_utc,
                    metrics={
                        "demand_m3h": demand_m3h,
                        "supply_m3h": supply_m3h,
                        "reservoir_level_pct": reservoir_pct,
                        "pressure_bar": pressure_bar,
                        "leakage_suspicion_score": 0.0,
                    },
                    units={"demand_m3h": "m³/h", "supply_m3h": "m³/h", "reservoir_level_pct": "%", "pressure_bar": "bar"},
                    source_name="India-WRIS / Kajauli Hydraulic Twin Model",
                    data_origin=DataOrigin.SIMULATED.value,
                    quality_status=QualityStatus.VALID.value,
                )
            )

        self.record_health(db, status="online", latency_ms=1.2)
        return records
