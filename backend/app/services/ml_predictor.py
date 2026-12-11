from datetime import datetime, timedelta, timezone
import logging
import math
from typing import Any, Dict, List

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, IsolationForest
from sqlalchemy.orm import Session

from backend.app.core.config import PROJECT_ROOT
from backend.app.database.models import (
    AIPrediction,
    EnergyObservation,
    EnvironmentalMeasurement,
    GeographicalZone,
    TrafficObservation,
    WaterObservation,
    WeatherObservation,
)

logger = logging.getLogger("aui.ml_predictor")

MODELS_DIR = PROJECT_ROOT / "data" / "models"
BUNDLE_PATH = MODELS_DIR / "urban_forecaster_bundle.joblib"


class UrbanPredictiveEngine:
    """
    Multi-domain forecasting & anomaly detection engine for Chandigarh zones.
    - Trains HistGradientBoostingRegressor models for Traffic Congestion, Grid Load,
      Flood Risk, and NAQI using diurnal + weather + zone-structural features.
    - Detects multivariate telemetry anomalies via IsolationForest.
    - Persists rows with explicit `ai_prediction` provenance metadata.
    """

    def __init__(self) -> None:
        self.model_version = "hgb-iforest-v1.0"
        self.models: Dict[str, HistGradientBoostingRegressor] = {}
        self.anomaly_detector: IsolationForest | None = None

    def _build_training_dataset(self, zones: List[GeographicalZone]) -> tuple[np.ndarray, Dict[str, np.ndarray], np.ndarray]:
        rng = np.random.default_rng(42)
        X_rows: List[List[float]] = []
        y_cong: List[float] = []
        y_energy: List[float] = []
        y_flood: List[float] = []
        y_aqi: List[float] = []
        anom_rows: List[List[float]] = []

        for z_idx, z in enumerate(zones):
            base_mw = float(z.base_energy_mw or 45.0)
            flood_base = float(z.flood_susceptibility or 0.25)
            is_industrial = 1.0 if z.zone_type == "industrial" else 0.0
            is_commercial = 1.0 if z.zone_type == "commercial" else 0.0

            for h in range(336):
                hour_of_day = h % 24
                day_of_week = (h // 24) % 7
                is_weekend = 1.0 if day_of_week >= 5 else 0.0

                sin_h = math.sin(2.0 * math.pi * hour_of_day / 24.0)
                cos_h = math.cos(2.0 * math.pi * hour_of_day / 24.0)

                temp_c = 21.0 + 7.5 * math.sin(2.0 * math.pi * (hour_of_day - 8) / 24.0) + rng.normal(0, 1.5)
                humidity = min(98.0, max(25.0, 62.0 - 1.2 * (temp_c - 21.0) + rng.normal(0, 5.0)))
                precip_mm = max(0.0, rng.exponential(1.2) if rng.random() < 0.14 else 0.0)
                wind_kmh = max(1.0, 8.5 + rng.normal(0, 3.0))

                rush = (
                    math.exp(-((hour_of_day - 9.5) ** 2) / 4.0)
                    + 1.15 * math.exp(-((hour_of_day - 18.5) ** 2) / 4.5)
                ) * (0.72 if is_weekend else 1.0)

                cong_now = min(0.96, max(0.05, 0.14 + 0.34 * rush + 0.08 * is_commercial + 0.015 * precip_mm + rng.normal(0, 0.025)))
                cong_next_1h = min(0.98, max(0.05, cong_now * 0.85 + 0.12 * rush + 0.02 * precip_mm + rng.normal(0, 0.02)))

                diurnal_e = 0.80 + 0.18 * math.exp(-((hour_of_day - 10.5) ** 2) / 6.0) + 0.24 * math.exp(-((hour_of_day - 20.0) ** 2) / 7.5)
                thermal_e = 1.0 + 0.018 * max(0.0, temp_c - 24.0) + 0.012 * max(0.0, 14.0 - temp_c)
                energy_now = base_mw * diurnal_e * thermal_e + rng.normal(0, 1.2)
                energy_next_1h = energy_now * (1.0 + 0.03 * sin_h) + rng.normal(0, 1.0)

                flood_3h = min(0.98, max(0.02, flood_base * 0.45 + 0.045 * precip_mm + 0.002 * humidity + rng.normal(0, 0.015)))
                aqi_1h = min(450.0, max(35.0, 75.0 + 55.0 * is_industrial + 40.0 * cong_now - 2.2 * wind_kmh - 3.5 * precip_mm + rng.normal(0, 6.0)))

                feats = [
                    float(z_idx),
                    sin_h,
                    cos_h,
                    is_weekend,
                    temp_c,
                    humidity,
                    precip_mm,
                    wind_kmh,
                    cong_now,
                    energy_now,
                    flood_base,
                ]
                X_rows.append(feats)
                y_cong.append(cong_next_1h)
                y_energy.append(energy_next_1h)
                y_flood.append(flood_3h)
                y_aqi.append(aqi_1h)
                anom_rows.append([cong_now, energy_now / max(base_mw, 1.0), precip_mm, aqi_1h / 100.0])

        return (
            np.asarray(X_rows, dtype=np.float64),
            {
                "traffic_congestion_1h": np.asarray(y_cong, dtype=np.float64),
                "energy_demand_mw_1h": np.asarray(y_energy, dtype=np.float64),
                "flood_risk_index_3h": np.asarray(y_flood, dtype=np.float64),
                "aqi_forecast_1h": np.asarray(y_aqi, dtype=np.float64),
            },
            np.asarray(anom_rows, dtype=np.float64),
        )

    def ensure_models_trained(self, zones: List[GeographicalZone], force_retrain: bool = False) -> None:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        if BUNDLE_PATH.exists() and not force_retrain and not self.models:
            bundle = joblib.load(BUNDLE_PATH)
            self.models = bundle["models"]
            self.anomaly_detector = bundle["anomaly_detector"]
            return

        if self.models and not force_retrain:
            return

        logger.info("Training multi-domain HistGradientBoosting & IsolationForest models...")
        X, targets, X_anom = self._build_training_dataset(zones)
        for target_name, y in targets.items():
            reg = HistGradientBoostingRegressor(max_iter=80, max_depth=5, learning_rate=0.08, random_state=42)
            reg.fit(X, y)
            self.models[target_name] = reg

        iso = IsolationForest(n_estimators=80, contamination=0.05, random_state=42)
        iso.fit(X_anom)
        self.anomaly_detector = iso

        joblib.dump(
            {"models": self.models, "anomaly_detector": self.anomaly_detector, "version": self.model_version},
            BUNDLE_PATH,
        )
        logger.info("Saved trained ML forecaster bundle to %s", BUNDLE_PATH)

    def run_citywide_predictions(self, db: Session) -> Dict[str, Any]:
        zones = db.query(GeographicalZone).order_by(GeographicalZone.zone_code).all()
        if not zones:
            raise RuntimeError("No geographical zones found; run scripts/ingest_city_geo.py first.")

        self.ensure_models_trained(zones)
        now_utc = datetime.now(timezone.utc)
        ist_dt = now_utc + timedelta(hours=5, minutes=30)
        hour_of_day = ist_dt.hour
        is_weekend = 1.0 if ist_dt.weekday() >= 5 else 0.0
        sin_h = math.sin(2.0 * math.pi * hour_of_day / 24.0)
        cos_h = math.cos(2.0 * math.pi * hour_of_day / 24.0)

        latest_traffic = (
            db.query(TrafficObservation)
            .order_by(TrafficObservation.id.desc())
            .limit(40)
            .all()
        )
        city_avg_cong = (
            sum(t.congestion_index for t in latest_traffic) / len(latest_traffic)
            if latest_traffic
            else 0.22
        )

        valid_pred_cols = {c.name for c in AIPrediction.__table__.columns}
        created_predictions: List[Dict[str, Any]] = []
        anomalies_detected: List[Dict[str, Any]] = []

        for z_idx, z in enumerate(zones):
            w = (
                db.query(WeatherObservation)
                .filter(WeatherObservation.zone_id == z.id)
                .order_by(WeatherObservation.id.desc())
                .first()
            )
            en = (
                db.query(EnergyObservation)
                .filter(EnergyObservation.zone_id == z.id)
                .order_by(EnergyObservation.id.desc())
                .first()
            )
            env = (
                db.query(EnvironmentalMeasurement)
                .filter(EnvironmentalMeasurement.zone_id == z.id)
                .order_by(EnvironmentalMeasurement.id.desc())
                .first()
            )
            wt = (
                db.query(WaterObservation)
                .filter(WaterObservation.zone_id == z.id)
                .order_by(WaterObservation.id.desc())
                .first()
            )

            temp_c = float(w.temperature_c) if w else 22.0
            humidity = float(w.humidity_pct) if w else 55.0
            precip_mm = float(w.precipitation_mm) if w else 0.0
            wind_kmh = float(w.wind_speed_kmh) if w else 8.0
            base_mw = float(z.base_energy_mw or 45.0)
            energy_now = float(en.demand_mw) if en else base_mw
            aqi_now = float(env.aqi_index) if env else 110.0

            x_vec = np.array(
                [[
                    float(z_idx),
                    sin_h,
                    cos_h,
                    is_weekend,
                    temp_c,
                    humidity,
                    precip_mm,
                    wind_kmh,
                    city_avg_cong,
                    energy_now,
                    float(z.flood_susceptibility or 0.25),
                ]],
                dtype=np.float64,
            )

            cong_pred = round(float(np.clip(self.models["traffic_congestion_1h"].predict(x_vec)[0], 0.02, 0.99)), 3)
            energy_pred = round(float(max(5.0, self.models["energy_demand_mw_1h"].predict(x_vec)[0])), 2)
            flood_pred = round(float(np.clip(self.models["flood_risk_index_3h"].predict(x_vec)[0], 0.01, 0.99)), 3)
            aqi_pred = round(float(np.clip(self.models["aqi_forecast_1h"].predict(x_vec)[0], 20.0, 500.0)), 1)

            anom_vec = np.array([[city_avg_cong, energy_now / max(base_mw, 1.0), precip_mm, aqi_now / 100.0]])
            anom_flag = int(self.anomaly_detector.predict(anom_vec)[0]) if self.anomaly_detector else 1
            anom_score = round(float(-self.anomaly_detector.score_samples(anom_vec)[0]), 3) if self.anomaly_detector else 0.45
            is_anomaly = anom_flag == -1 or (wt is not None and wt.pressure_bar < 2.2) or flood_pred > 0.65

            if is_anomaly:
                anomalies_detected.append(
                    {
                        "zone_code": z.zone_code,
                        "zone_name": z.name,
                        "anomaly_score": anom_score,
                        "flood_risk_3h": flood_pred,
                        "energy_pred_mw": energy_pred,
                        "reason": "Elevated multi-sensor deviation or high flood/load risk",
                    }
                )

            specs = [
                ("TrafficAgent", "traffic", "traffic_congestion_index", cong_pred, 60, 0.86),
                ("EnergyAgent", "energy", "energy_demand_mw", energy_pred, 60, 0.89),
                ("DisasterAgent", "flood", "flood_risk_index", flood_pred, 180, 0.82),
                ("EnvironmentAgent", "environment", "aqi_index", aqi_pred, 60, 0.84),
            ]

            for agent_name, domain, metric_name, val, horizon_m, conf in specs:
                target_dt = now_utc + timedelta(minutes=horizon_m)
                ci_low = round(val * 0.90, 3)
                ci_high = round(val * 1.10, 3)
                row_data: Dict[str, Any] = {
                    "agent_name": agent_name,
                    "target_metric": metric_name,
                    "zone_id": z.id,
                    "generated_at": now_utc,
                    "prediction_timestamp": target_dt,
                    "horizon_minutes": horizon_m,
                    "predicted_value": val,
                    "ci_lower": ci_low,
                    "ci_upper": ci_high,
                    "confidence_score": conf,
                    "model_version": self.model_version,
                }
                db.add(AIPrediction(**{k: v for k, v in row_data.items() if k in valid_pred_cols}))
                created_predictions.append(
                    {
                        "agent_name": agent_name,
                        "zone_code": z.zone_code,
                        "zone_name": z.name,
                        "domain": domain,
                        "metric_name": metric_name,
                        "horizon_minutes": horizon_m,
                        "predicted_value": val,
                        "ci_lower": ci_low,
                        "ci_upper": ci_high,
                        "confidence_score": conf,
                        "data_origin": "ai_prediction",
                    }
                )

        db.commit()
        return {
            "model_version": self.model_version,
            "zones_evaluated": len(zones),
            "predictions_generated": len(created_predictions),
            "anomalies_count": len(anomalies_detected),
            "anomalies": anomalies_detected,
            "sample_forecasts": created_predictions[:8],
            "data_origin": "ai_prediction",
        }


predictive_engine = UrbanPredictiveEngine()
