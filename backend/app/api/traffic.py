from typing import Any, Dict, List
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database.models import Intersection, TrafficObservation
from backend.app.database.session import get_db
from backend.app.services.traffic_twin import traffic_twin

router = APIRouter(prefix="/api/v1/traffic", tags=["Traffic Digital Twin (SUMO + TraCI)"])


class SignalOverrideRequest(BaseModel):
    tls_id: str = Field(..., description="Traffic Light System ID (or 'sector17_chowk')")
    green_duration_s: float = Field(..., ge=15.0, le=90.0, description="Target green phase duration in seconds")


@router.post("/step")
def step_traffic_simulation(
    ticks: int = Query(15, ge=1, le=300, description="Simulation seconds to advance"),
    demand_multiplier: float = Query(1.0, ge=0.2, le=2.5, description="Traffic demand stress multiplier"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return traffic_twin.step_simulation(db=db, ticks=ticks, demand_multiplier=demand_multiplier)


@router.post("/signals/override")
def override_traffic_signal(payload: SignalOverrideRequest) -> Dict[str, Any]:
    return traffic_twin.apply_signal_phase_override(
        tls_id=payload.tls_id,
        green_duration_s=payload.green_duration_s,
    )


@router.get("/state")
def get_latest_traffic_state(
    limit: int = Query(40, ge=5, le=200),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    rows = (
        db.query(TrafficObservation, Intersection)
        .join(Intersection, TrafficObservation.intersection_id == Intersection.id)
        .order_by(TrafficObservation.id.desc())
        .limit(limit)
        .all()
    )
    corridors: List[Dict[str, Any]] = []
    for obs, inter in rows:
        corridors.append(
            {
                "observation_id": obs.id,
                "intersection_id": inter.id,
                "osm_node_id": inter.osm_node_id,
                "has_traffic_signal": inter.has_traffic_signal,
                "vehicle_count": obs.vehicle_count,
                "avg_speed_kph": obs.avg_speed_kph,
                "congestion_index": obs.congestion_index,
                "queue_length_m": obs.queue_length_m,
                "source_name": obs.source_name,
                "data_origin": obs.data_origin,
                "observed_at": obs.observed_at,
            }
        )

    avg_cong = round(sum(c["congestion_index"] for c in corridors) / max(len(corridors), 1), 3)
    return {
        "sim_step": traffic_twin.sim_step_count,
        "traci_active": traffic_twin.traci_active,
        "active_tls_ids": traffic_twin.active_tls_ids[:15],
        "active_tls_overrides": traffic_twin.tls_overrides,
        "avg_congestion_index": avg_cong,
        "corridors": corridors,
    }
