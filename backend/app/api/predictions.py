from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database.models import AIPrediction, GeographicalZone
from backend.app.database.session import get_db
from backend.app.services.ml_predictor import predictive_engine

router = APIRouter(prefix="/api/v1/predictions", tags=["AI Forecasting & Anomaly Detection"])

DOMAIN_TO_AGENT = {
    "traffic": "TrafficAgent",
    "energy": "EnergyAgent",
    "flood": "DisasterAgent",
    "environment": "EnvironmentAgent",
}


@router.post("/run")
def run_ai_forecasts(db: Session = Depends(get_db)) -> Dict[str, Any]:
    return predictive_engine.run_citywide_predictions(db)


@router.get("/latest")
def get_latest_predictions(
    domain: Optional[str] = Query(None, description="traffic | energy | flood | environment"),
    limit: int = Query(25, ge=5, le=100),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    query = (
        db.query(AIPrediction, GeographicalZone)
        .join(GeographicalZone, AIPrediction.zone_id == GeographicalZone.id)
        .order_by(AIPrediction.id.desc())
    )
    if domain:
        agent = DOMAIN_TO_AGENT.get(domain.lower())
        if agent:
            query = query.filter(AIPrediction.agent_name == agent)

    rows = query.limit(limit).all()
    items: List[Dict[str, Any]] = []
    for pred, zone in rows:
        items.append(
            {
                "id": pred.id,
                "agent_name": pred.agent_name,
                "zone_code": zone.zone_code,
                "zone_name": zone.name,
                "metric_name": pred.target_metric,
                "horizon_minutes": pred.horizon_minutes,
                "predicted_value": pred.predicted_value,
                "ci_lower": pred.ci_lower,
                "ci_upper": pred.ci_upper,
                "model_version": pred.model_version,
                "data_origin": "ai_prediction",
                "target_time": pred.prediction_timestamp,
            }
        )

    return {"count": len(items), "predictions": items}
