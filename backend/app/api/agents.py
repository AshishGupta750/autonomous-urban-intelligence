from datetime import datetime, timezone
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database.models import AgentDecision
from backend.app.database.session import get_db
from backend.app.services.multi_agent_coordinator import coordinator

router = APIRouter(prefix="/api/v1/agents", tags=["Multi-Agent Autonomous Coordinator"])


@router.post("/cycle")
def trigger_multi_agent_cycle(
    scenario_stress: str = Query("normal", description="normal | monsoon_surge | heatwave_peak"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if scenario_stress not in {"normal", "monsoon_surge", "heatwave_peak"}:
        raise HTTPException(status_code=400, detail="Invalid scenario_stress value.")
    return coordinator.run_coordination_cycle(db=db, scenario_stress=scenario_stress)


@router.get("/decisions")
def list_recent_decisions(
    limit: int = Query(25, ge=5, le=100),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    rows = db.query(AgentDecision).order_by(AgentDecision.id.desc()).limit(limit).all()
    items: List[Dict[str, Any]] = []
    for dec in rows:
        payload = dict(dec.action_payload_json or {})
        items.append(
            {
                "id": dec.id,
                "session_id": dec.session_id,
                "agent_name": dec.agent_name,
                "zone_code": payload.get("zone_code", "CHD-ALL"),
                "zone_name": payload.get("zone_name", "Chandigarh"),
                "action_type": dec.action_type,
                "target_entity": payload.get("target_entity"),
                "parameter_value": payload.get("parameter_value"),
                "unit": payload.get("unit"),
                "reward_estimate": dec.reward_estimate,
                "is_coordinated": dec.is_coordinated,
                "is_advisory_only": dec.is_advisory_only,
                "execution_status": payload.get("execution_status", "executed"),
                "rationale": dec.explanation_text,
                "timestamp": dec.decision_timestamp,
            }
        )
    return {"count": len(items), "decisions": items}


@router.post("/decisions/{decision_id}/approve")
def approve_advisory_decision(decision_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    dec = db.query(AgentDecision).filter(AgentDecision.id == decision_id).first()
    if not dec:
        raise HTTPException(status_code=404, detail=f"AgentDecision {decision_id} not found.")
    payload = dict(dec.action_payload_json or {})
    payload["execution_status"] = "executed"
    payload["approved_by"] = "human_operator"
    payload["approved_at"] = datetime.now(timezone.utc).isoformat()
    dec.is_advisory_only = False
    dec.action_payload_json = payload
    db.commit()
    return {"decision_id": dec.id, "is_advisory_only": dec.is_advisory_only, "execution_status": "executed"}
