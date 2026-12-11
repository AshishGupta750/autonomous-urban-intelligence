import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, Union
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database.models import AgentDecision, GeographicalZone, TrafficObservation
from backend.app.database.session import SessionLocal, get_db
from backend.app.services.emergency_router import emergency_service

router = APIRouter(tags=["Emergency Dispatch & Real-Time WebSocket"])


class EmergencyDispatchRequest(BaseModel):
    incident_type: str = Field("medical", description="medical | traffic_accident | fire | flood_rescue")
    severity: Union[int, str] = Field(4, description="Severity level 1-5 (or low/medium/high/critical)")
    latitude: float = Field(30.7415, description="Incident latitude inside Chandigarh")
    longitude: float = Field(76.7680, description="Incident longitude inside Chandigarh")


@router.post("/api/v1/emergency/dispatch")
def dispatch_emergency(payload: EmergencyDispatchRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    return emergency_service.dispatch_incident(
        db=db,
        incident_type=payload.incident_type,
        severity=payload.severity,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )


@router.get("/api/v1/emergency/active")
def get_active_emergencies(db: Session = Depends(get_db)) -> Dict[str, Any]:
    events = emergency_service.list_active_events(db=db)
    return {"count": len(events), "events": events}


@router.post("/api/v1/emergency/{event_id}/resolve")
def resolve_emergency(event_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    res = emergency_service.resolve_event(db=db, event_id=event_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"EmergencyEvent {event_id} not found.")
    return res


def _build_live_snapshot() -> Dict[str, Any]:
    db = SessionLocal()
    try:
        zones_count = db.query(GeographicalZone).count()
        recent_traffic = db.query(TrafficObservation).order_by(TrafficObservation.id.desc()).limit(20).all()
        avg_cong = round(
            sum(t.congestion_index for t in recent_traffic) / max(len(recent_traffic), 1),
            3,
        )
        latest_decisions = db.query(AgentDecision).order_by(AgentDecision.id.desc()).limit(5).all()
        active_emergencies = emergency_service.list_active_events(db=db, limit=5)

        return jsonable_encoder(
            {
                "type": "urban_twin_pulse",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "city": "Chandigarh",
                "zones_count": zones_count,
                "avg_congestion_index": avg_cong,
                "recent_decisions": [
                    {
                        "id": d.id,
                        "agent_name": d.agent_name,
                        "action_type": d.action_type,
                        "reward_estimate": d.reward_estimate,
                    }
                    for d in latest_decisions
                ],
                "active_emergencies": active_emergencies,
            }
        )
    finally:
        db.close()


@router.websocket("/ws/urban-stream")
async def urban_stream_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            snapshot = _build_live_snapshot()
            await websocket.send_json(snapshot)
            await asyncio.sleep(2.0)
    except WebSocketDisconnect:
        pass
